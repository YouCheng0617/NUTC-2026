import { isValidId } from "../../lib/validateHelper.js";
import type { Response, Request } from "express";
import { isAiRequest, type AuthRequest } from "../middleware/auth.middleware.js";
import { getPendingNotesForAi, applyNoteReview } from "../game/sticky-note/sticky-note.service.js";
import {
    getAllMembers,
    changeMemberStatus,
    changeMemberRole,
    getAllBottlesForAdmin,
    updateBottleStatus,
    deleteBottleByAdmin,
    deleteMemberByAdmin,
    getReportedBottles,
    dismissBottleReports,
    getAllComments,
    getAllCustomerServiceTickets,
    getCustomerServiceTicketForAdmin,
    replyCustomerServiceTicket,
    updateCustomerServiceStatus,
    deleteCustomerServiceTicket
} from "./admin.service.js";
import { revealAnonymousAuthor } from "./admin.service.js";

export class AdminController {

    /* 🎭 管理員查匿名作者／留言者的真實身分（前台點「匿名使用者」用） */
    async revealAnonymousController(req: AuthRequest, res: Response) {
        try {
            // adminCheck 也放行 AI 的金鑰；查匿名身分只給真正登入的管理員，才留得下是誰查的
            if (!req.user) {
                return res.status(403).json({ message: "權限不足！您不是管理員 🚫" });
            }
            const type = req.params.type;
            const id = Number(req.params.id);
            if ((type !== "bottle" && type !== "comment") || !isValidId(id)) {
                return res.status(400).json({ message: "無效的查詢" });
            }
            const author = await revealAnonymousAuthor(type, id);
            if (!author) {
                return res.status(404).json({ message: "找不到這筆資料" });
            }
            // 留紀錄：哪個管理員查了誰
            console.log(`🎭 管理員 #${req.user?.member_id} 查看了 ${type} #${id} 的作者（#${author.member_id}）`);
            return res.status(200).json({ data: author });
        } catch (error) {
            console.error("revealAnonymousController 錯誤:", error);
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }

    /*獲取會員列表*/
    async getMembersList(req: Request, res: Response) {
        try {
            const members = await getAllMembers();
            res.status(200).json({
                message: "會員列表獲取成功",
                data: members
            });
        } catch (error) {
            console.error("Error fetching members list:", error);
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*更新會員狀態*/
    async updateMemberStatus(req: Request, res: Response) {
        try {
            const memberId = Number(req.params.memberId);
            const { newStatus } = req.body;

            if (!isValidId(memberId)) {
                return res.status(400).json({ message: "無效的會員 ID" });
            }

            const validStatuses = ["ACTIVE", "INACTIVE", "BANNED"];
            if (!validStatuses.includes(newStatus)) {
                return res.status(400).json({ message: "無效的狀態值，只能是 ACTIVE、INACTIVE 或 BANNED" });
            }

            const updatedMember = await changeMemberStatus(memberId, newStatus as "ACTIVE" | "INACTIVE" | "BANNED");
            res.status(200).json({
                message: "會員狀態更新成功",
                data: updatedMember
            });
        } catch (error) {
            if (error instanceof Error && error.message.includes("已註銷")) {
                return res.status(400).json({ message: error.message });
            }
            console.error("Error updating member status:", error);
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*變更會員權限 (升為管理員 / 取消管理員)*/
    async updateMemberRole(req: AuthRequest, res: Response) {
        try {
            // 權限變更必須由真人管理員操作，AI 金鑰不可使用
            const operatorId = req.user?.member_id;
            if (!operatorId) {
                return res.status(403).json({ message: "此操作需使用管理員帳號登入後執行" });
            }

            const memberId = Number(req.params.memberId);
            const { role } = req.body ?? {};

            if (!isValidId(memberId)) {
                return res.status(400).json({ message: "無效的會員 ID" });
            }
            if (role !== "USER" && role !== "ADMIN") {
                return res.status(400).json({ message: "無效的權限值，只能是 USER 或 ADMIN" });
            }
            // 不能改自己的權限，避免管理員不小心把自己降級而沒人能管理後台
            if (memberId === operatorId) {
                return res.status(400).json({ message: "不能變更自己的權限" });
            }

            const updatedMember = await changeMemberRole(memberId, role);
            res.status(200).json({
                message: role === "ADMIN" ? "已將該會員升為管理員" : "已取消該會員的管理員權限",
                data: updatedMember
            });
        } catch (error: any) {
            if (error.message === "MEMBER_NOT_FOUND") {
                return res.status(404).json({ message: "找不到該會員，請檢查會員 ID" });
            }
            console.error("Error updating member role:", error);
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*獲取瓶子列表*/
    async getBottlesList(req: Request, res: Response) {
        try {
            const bottles = await getAllBottlesForAdmin();
            // AI 審核程式來拿清單時，順便附上待審的便利貼（編號是負數）；管理員的後台畫面不會看到
            const notes = isAiRequest(req) ? await getPendingNotesForAi() : [];
            res.status(200).json({
                message: "全站瓶子列表獲取成功",
                data: [...bottles, ...notes]
            });
        } catch (error) {
            console.error("Error fetching bottles list:", error);
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*審核瓶子*/
    async reviewBottle(req: Request, res: Response) {
        try {
            // 🌟 因為 Router 已經掛了 adminCheck，能進來這裡的「絕對是人類管理員」，所以不用再檢查身分了！

            const { bottle_id, status, violation_reason } = req.body;
            if (!bottle_id || status === undefined || ![1, 2].includes(status)) {
                return res.status(400).json({
                    message: "請提供有效的 bottle_id 和 status，並且狀態只能是 1 (通過) 或 2 (違規)"
                });
            }

            // 負數編號是便利貼（見 getPendingNotesForAi）：寫回便利貼的審核結果
            if (typeof bottle_id === "number" && Number.isInteger(bottle_id) && bottle_id < 0) {
                const found = await applyNoteReview(-bottle_id, status === 1, violation_reason);
                if (!found) return res.status(404).json({ message: "找不到該便利貼" });
                return res.status(200).json({
                    message: `便利貼 #${-bottle_id} 審核結果：${status === 1 ? '通過' : '違規'}`,
                    data: { status, violation_reason: status === 1 ? null : (violation_reason || null) }
                });
            }

            // 呼叫 Service 執行更新 (Service 不用改，維持我們剛剛寫的那樣)
            const updateBottle = await updateBottleStatus(bottle_id, status, violation_reason);

            return res.status(200).json({
                message: `管理員已將瓶子 #${bottle_id} 的狀態更新為：${status === 1 ? '安全通過 🟢' : '違規下架 🔴'}`,
                data: {
                    status: updateBottle.status,
                    violation_reason: updateBottle.violation_reason
                }
            });

        } catch (error: any) {
            console.error("管理員審核瓶子時發生錯誤:", error);
            if (error.code === 'P2025') {
                return res.status(404).json({ message: "找不到該漂流瓶，請檢查瓶子 ID" });
            }
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*刪除瓶子*/
    async deleteBottle(req: Request, res: Response) {
        try {
            const bottleId = Number(req.params.bottleId);

            if (!isValidId(bottleId)) {
                return res.status(400).json({ message: "無效的瓶子 ID" });
            }
            await deleteBottleByAdmin(bottleId);
            return res.status(200).json({ message: "漂流瓶已成功刪除" });

        } catch (error: any) {
            if (error.message === "BOTTLE_NOT_FOUND" || error.code === 'P2025') {
                return res.status(404).json({ message: "找不到該漂流瓶，請檢查瓶子 ID" });
            }
            console.error("Error deleting bottle:", error);
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*刪除會員*/
    async deleteMember(req: Request, res: Response) {
        try {
            const memberId = Number(req.params.memberId);

            if (!isValidId(memberId)) {
                return res.status(400).json({ message: "無效的會員 ID" });
            }
            await deleteMemberByAdmin(memberId);
            return res.status(200).json({ message: "會員已成功刪除" });

        } catch (error: any) {
            if (error.message === "MEMBER_NOT_FOUND") {
                return res.status(404).json({ message: "找不到該會員，請檢查會員 ID" });
            }
            console.error("Error deleting member:", error);
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*獲取被檢舉的瓶子列表*/
    async getReportedBottlesController(req: Request, res: Response) {
        try {
            const reportedBottles = await getReportedBottles();

            return res.status(200).json({
                message: "成功獲取被檢舉的瓶子列表",
                data: reportedBottles
            });
        } catch (error: any) {
            console.error("Error fetching reported bottles:", error);
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    /*檢舉不成立：瓶子沒問題，把待處理的檢舉結案*/
    async dismissBottleReportsController(req: Request, res: Response) {
        try {
            const bottleId = Number(req.params.bottleId);
            if (!isValidId(bottleId)) {
                return res.status(400).json({ message: "無效的瓶子 ID" });
            }
            const count = await dismissBottleReports(bottleId);
            return res.status(200).json({
                message: `瓶子 #${bottleId} 的 ${count} 筆檢舉已判定不成立`,
                data: { count }
            });
        } catch (error: any) {
            if (error.message === "BOTTLE_NOT_FOUND") {
                return res.status(404).json({ message: "找不到該漂流瓶，請檢查瓶子 ID" });
            }
            console.error("Error dismissing bottle reports:", error);
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
    async getAllCommentsController(req: Request, res: Response) {
        try {
            const comments = await getAllComments();
            return res.status(200).json({
                message: "所有留言獲取成功",
                data: comments
            });
        } catch (error: any) {
            console.error("Error fetching comments:", error);
            return res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }

    /* 獲取所有客服問題列表 */
    async getAllCustomerServices(req: Request, res: Response) {
        try {
            const status = req.query.status !== undefined ? Number(req.query.status) : undefined;
            const tickets = await getAllCustomerServiceTickets(status);
            res.status(200).json({
                message: "客服問題列表獲取成功",
                data: tickets
            });
        } catch (error) {
            console.error("Error fetching customer services:", error);
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }

    /* 獲取單筆客服問題詳情 */
    async getCustomerServiceDetail(req: Request, res: Response) {
        try {
            const id = Number(req.params.id);
            if (!isValidId(id)) {
                return res.status(400).json({ message: "無效的客服問題 ID" });
            }
            const ticket = await getCustomerServiceTicketForAdmin(id);
            if (!ticket) {
                return res.status(404).json({ message: "找不到該筆客服紀錄" });
            }
            res.status(200).json({
                message: "客服問題詳情獲取成功",
                data: ticket
            });
        } catch (error) {
            console.error("Error fetching customer service detail:", error);
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }

    /* 管理員回覆客服問題 */
    async replyCustomerService(req: Request, res: Response) {
        try {
            const id = Number(req.params.id || req.body.id || req.body.ticket_id);
            const { reply, status } = req.body;

            if (!isValidId(id)) {
                return res.status(400).json({ message: "請提供有效的客服問題 ID" });
            }
            if (!reply || typeof reply !== "string" || !reply.trim()) {
                return res.status(400).json({ message: "請輸入回覆內容" });
            }

            const newStatus = status !== undefined ? Number(status) : 2; // 預設 2 (已回覆/結案)
            const updated = await replyCustomerServiceTicket(id, reply, newStatus);

            res.status(200).json({
                message: "回覆成功，已同步發送通知給使用者！",
                data: updated
            });
        } catch (error: any) {
            console.error("Error replying to customer service:", error);
            if (error.code === 'P2025') {
                return res.status(404).json({ message: "找不到該客服問題" });
            }
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }

    /* 管理員更新客服問題狀態 */
    async updateCustomerServiceStatus(req: Request, res: Response) {
        try {
            const id = Number(req.params.id);
            const { status } = req.body;

            if (!isValidId(id) || status === undefined || isNaN(Number(status))) {
                return res.status(400).json({ message: "請提供有效的 ID 與 status 數值" });
            }

            const updated = await updateCustomerServiceStatus(id, Number(status));
            res.status(200).json({
                message: "客服狀態更新成功",
                data: updated
            });
        } catch (error: any) {
            if (error.code === 'P2025') {
                return res.status(404).json({ message: "找不到該客服紀錄" });
            }
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }

    /* 管理員刪除客服紀錄 */
    async deleteCustomerService(req: Request, res: Response) {
        try {
            const id = Number(req.params.id);
            if (!isValidId(id)) {
                return res.status(400).json({ message: "無效的客服問題 ID" });
            }
            await deleteCustomerServiceTicket(id);
            res.status(200).json({ message: "客服紀錄已刪除" });
        } catch (error: any) {
            if (error.code === 'P2025') {
                return res.status(404).json({ message: "找不到該客服紀錄" });
            }
            res.status(500).json({ message: "內部伺服器錯誤" });
        }
    }
}