import { isValidId, checkProfileText } from "../../lib/validateHelper.js";
import { checkLinks } from "../../lib/linkGuard.js";
import type { Request, Response } from "express";
import { type AuthRequest } from "../middleware/auth.middleware.js";
import { PendingDeletionError, createMember, loginMember, forgotPassword, resetPassword, updateMember, followMember, getFollowedMembers, getFollowerList, verifyEmail, resendVerification } from "./auth.service.js";
import { countHelper } from "../../lib/countHelper.js";
import { verifyCaptcha } from "../../lib/captchaHelper.js";
import prisma from "../../lib/prisma.js";
import { consumeUnlockToken } from "../../lib/loginLock.js";
import { resendCancelLink } from "../account-deletion/accountDeletion.service.js";
import { loginAccountLimiter, loginAccountKey } from "../../lib/rateLimiter.js";
/*
 * 後悔期內登入：重寄取消連結並告訴使用者
 * 訊息避開「鎖定、封鎖、過多、未啟用」等字，login.html 會依這些字改顯示別的訊息
 */
const pendingDeletionMessage = async (memberId: number) => {
    try {
        const resend = await resendCancelLink(memberId);
        const date = resend.scheduledAt
            ? resend.scheduledAt.toLocaleString("zh-TW", { timeZone: "Asia/Taipei", hour12: false })
            : "近期";
        const head = `此帳號已申請註銷，將於 ${date} 正式註銷。`;
        switch (resend.result) {
            case "SENT":
                return head + "「取消註銷」的連結已重新寄到你的信箱，點信中按鈕即可恢復帳號。";
            case "COOLDOWN":
                return head + `取消連結剛寄出不久，請先檢查信箱（含垃圾郵件匣），${resend.waitMinutes} 分鐘後才能再寄一次。`;
            case "LIMIT":
                return head + "取消連結已重寄多次，請檢查信箱（含垃圾郵件匣），或聯繫客服協助。";
            default:
                return head + "取消連結暫時寄不出去，請稍後再試，或聯繫客服協助。";
        }
    } catch (err) {
        console.error("重寄取消註銷連結失敗:", err);
        return "此帳號已申請註銷，請點註銷信中的連結取消註銷，或稍後再試。";
    }
};

const ZODIAC_SIGNS = ["牡羊座", "金牛座", "雙子座", "巨蟹座", "獅子座", "處女座", "天秤座", "天蠍座", "射手座", "魔羯座", "摩羯座", "水瓶座", "雙魚座"]; // 後端 signHelper 算出來是「魔羯座」，舊資料可能是「摩羯座」

export class AuthController {

    async login(req: Request, res: Response) {
        try {
            const { email, password, captchaId, userInput } = req.body;
            if (!captchaId || !userInput) {
                return res.status(400).json({ message: "驗證碼為必填欄位" });
            }
            if (!verifyCaptcha(captchaId, userInput)) {
                return res.status(400).json({ message: "驗證碼錯誤或已過期，請重新輸入" });
            }
            /*只接受字串，傳物件或陣列進來會讓後面的 trim 拋出內部例外*/
            if (typeof email !== "string" || typeof password !== "string" || !email || !password) {
                return res.status(400).json({ message: "信箱與密碼為必填欄位" });
            }
            const token = await loginMember(email, password);

            res.status(200).json({
                message: "登入成功!歡迎回來",
                data: { result: token }

            });
        } catch (error) {
            if (error instanceof PendingDeletionError) {
                return res.status(403).json({
                    message: await pendingDeletionMessage(error.memberId),
                    code: "PENDING_DELETION",
                });
            }
            res.status(400).json({
                message: error instanceof Error ? error.message : "登入失敗"
            });
        }
    }

    /*呼叫註冊服務，處理會員註冊邏輯*/
    async register(req: Request, res: Response) {
        try {
            const newMember = await createMember(req.body);
            const displayData = {
                member_id: countHelper(newMember.member_id),
                email: newMember.email,
                name: newMember.name,
            };
            res.status(201).json({
                message: "註冊成功!我們已寄出驗證信，請至信箱完成驗證後才能登入",
                data: displayData
            });
        } catch (error) {
            res.status(400).json({
                message: error instanceof Error ? error.message : "註冊失敗"
            });
        }
    }

    /*點擊信件連結，驗證信箱並啟用帳號*/
    async verifyEmail(req: Request, res: Response) {
        try {
            const token = (req.body?.token ?? req.query?.token) as string;
            if (!token) {
                return res.status(400).json({ message: "缺少驗證憑證，請從信件中的連結進入。" });
            }

            const result = await verifyEmail(token);
            return res.status(200).json({
                message: result.alreadyVerified ? "此信箱已完成驗證，請直接登入" : "信箱驗證成功!帳號已啟用，請前往登入",
                data: { alreadyVerified: result.alreadyVerified }
            });

        } catch (error) {
            if (error instanceof Error) {
                return res.status(400).json({ message: error.message });
            }
            console.error('verifyEmail Controller 錯誤:', error);
            return res.status(500).json({ message: '伺服器發生錯誤，請稍後再試' });
        }
    }

    /*重新發送驗證信*/
    async resendVerification(req: Request, res: Response) {
        try {
            const { email } = req.body;
            if (!email) {
                return res.status(400).json({ message: "請提供註冊的信箱" });
            }

            await resendVerification(email);
            /*不論帳號是否存在都回相同訊息，避免被探測會員信箱*/
            return res.status(200).json({
                message: "若該信箱尚未完成驗證，我們已重新寄出驗證信，請檢查您的信箱"
            });

        } catch (error) {
            if (error instanceof Error) {
                return res.status(400).json({ message: error.message });
            }
            console.error('resendVerification Controller 錯誤:', error);
            return res.status(500).json({ message: '伺服器發生錯誤，請稍後再試' });
        }
    }
    /*點登入暫停通知信裡的「是我本人」：解除被暫停的那台裝置，以及目前點連結的這台*/
    async unlockLogin(req: Request, res: Response) {
        try {
            const { token } = req.body;
            if (!token || typeof token !== "string") {
                return res.status(400).json({ message: "缺少解除憑證，請從信件中的連結進入。" });
            }

            const record = consumeUnlockToken(token);
            if (!record) {
                return res.status(400).json({ message: "解除連結已失效或已使用過，請稍後直接重新登入，或使用忘記密碼重設。" });
            }

            await loginAccountLimiter.resetKey(loginAccountKey(record.email, record.lockedIp));
            await loginAccountLimiter.resetKey(loginAccountKey(record.email, req.ip ?? ""));

            return res.status(200).json({ message: "已解除登入暫停，請重新登入。" });

        } catch (error) {
            console.error('unlockLogin Controller 錯誤:', error);
            return res.status(500).json({ message: '伺服器發生錯誤，請稍後再試' });
        }
    }

    async logout(req: Request, res: Response) {
        try {
            const token = req.headers.authorization?.split(" ")[1] as string;
            const member_id = (req as any).user?.member_id;

            await prisma.blacklistedToken.create({
                data: {
                    token: token,
                    member_id: member_id!,
                }
            });
            return res.status(200).json({ message: "登出成功" });
        } catch (error) {
            return res.status(500).json({ message: "登出過程出了一點小意外" });
        }
    }
    async forgotPassword(req: Request, res: Response) {
        try {
            const { email } = req.body;
            if (!email) {
                return res.status(400).json({ message: "請提供註冊的信箱" });
            }

            const resetToken = await forgotPassword(email);
            res.status(200).json({
                message: "密碼重設信已寄送，請檢查您的信箱",
            });

        } catch (error) {
            console.error('forgotPassword Controller 錯誤:', error);
            return res.status(500).json({ message: '伺服器發生錯誤，請稍後再試' });
        }
    }
    async resetPassword(req: Request, res: Response) {
        try {
            const { token, newPassword } = req.body;
            if (!token || !newPassword) {
                return res.status(400).json({ message: "請提供重設密碼所需的憑證和新密碼" });
            }
            await resetPassword(token, newPassword);
            res.status(200).json({ message: "密碼重設成功" });

        } catch (error) {
            if (error instanceof Error) {
                return res.status(400).json({ message: error.message });
            }

            console.error('resetPassword Controller 錯誤:', error);
            return res.status(500).json({ message: '伺服器發生錯誤，請稍後再試' });
        }
    }
    async updateMemberData(req: Request, res: Response) {
        try {
            const memberId = (req as any).user?.member_id;

            if (!memberId) {
                return res.status(400).json({ message: "未授權，請先登入" });
            }
            const { name, birthday, blood_type, bio, gender, constellation, hide_follow_lists, allow_follow } = req.body;

            /*性別只收這幾種，空字串代表未填寫（以前漏收，前端送來的性別都沒存到）*/
            if (gender !== undefined && !["", "男", "女", "不公開"].includes(gender)) {
                return res.status(400).json({ message: "性別只能是男、女、不公開或不填" });
            }
            if (constellation !== undefined && !["", ...ZODIAC_SIGNS].includes(constellation)) {
                return res.status(400).json({ message: "星座格式錯誤" });
            }
            if (hide_follow_lists !== undefined && typeof hide_follow_lists !== "boolean") {
                return res.status(400).json({ message: "hide_follow_lists 必須是 true 或 false" });
            }
            if (allow_follow !== undefined && typeof allow_follow !== "boolean") {
                return res.status(400).json({ message: "allow_follow 必須是 true 或 false" });
            }
            const textError = checkProfileText({ name, bio, blood_type });
            if (textError) {
                return res.status(400).json({ message: textError });
            }

            // 自介也支援 Markdown 連結，一樣要檢查
            const linkError = await checkLinks(name, bio);
            if (linkError) return res.status(400).json({ message: linkError });

            const updatedMember = await updateMember(memberId, {
                name,
                birthday,
                blood_type,
                bio,
                gender,
                constellation,
                hide_follow_lists,
                allow_follow
            });
            res.status(200).json({ message: "會員資料更新成功", data: updatedMember });

        } catch (error: any) {
            if (error.message === "生日格式錯誤，請使用有效的日期格式!") {
                return res.status(400).json({ message: error.message });
            }
            if (error.message === "找不到該會員，無法更新資料。") {
                return res.status(404).json({ message: error.message });
            }

            console.error('updateMemberData Controller 錯誤:', error);
            /*錯誤細節只留在伺服器 log，不回傳給前端*/
            return res.status(500).json({ message: '伺服器發生錯誤，請稍後再試' });
        }
    }
    async followMembers(req: AuthRequest, res: Response) {
        try {
            const followerId = req.user?.member_id;
            const followedId = Number(req.body.followedId);

            if (!followerId || !isValidId(followedId)) {
                return res.status(400).json({ message: "請提供有效的會員 ID" });
            }

            const result = await followMember(followerId, followedId);
            res.status(200).json({
                message: result.message,
                data: {
                    isFollowing: result.isFollowing
                }
            });

        } catch (error: any) {
            if (error.message === "CANNOT_FOLLOW_SELF") {
                return res.status(400).json({ message: "不能追蹤自己喔！" });
            }
            if (error.message === "TARGET_NOT_FOUND") {
                return res.status(404).json({ message: "找不到該名會員" });
            }
            if (error.message === "FOLLOW_NOT_ALLOWED") {
                return res.status(403).json({ code: "FOLLOW_NOT_ALLOWED", message: "對方目前不開放追蹤" });
            }

            console.error("追蹤會員發生錯誤:", error);
            return res.status(500).json({ message: "伺服器內部錯誤" });
        }
    }
    async getFollowerListData(req: AuthRequest, res: Response) {
        try {
            const memberId = req.user?.member_id!;
            const followers = await getFollowerList(memberId);

            return res.status(200).json({
                message: "成功獲取粉絲列表",
                data: followers
            });

        } catch (error: any) {
            console.error("獲取粉絲列表錯誤:", error);
            return res.status(500).json({ message: "伺服器內部錯誤" });
        }
    }
    async getFollowingList(req: AuthRequest, res: Response) {
        try {
            const memberId = req.user?.member_id;
            const following = await getFollowedMembers(memberId!);

            return res.status(200).json({
                message: "成功獲取追蹤中列表",
                data: following
            });

        } catch (error: any) {
            console.error("獲取追蹤中列表錯誤:", error);
            return res.status(500).json({ message: "伺服器內部錯誤" });
        }
    }
}
export const authController = new AuthController();