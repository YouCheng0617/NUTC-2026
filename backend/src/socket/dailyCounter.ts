import { Prisma } from '../generated/prisma/index.js';
import prisma from '../lib/prisma.js';

/*
 * 海兔遊戲的每日次數／冷卻，存在資料庫的 DailyCounter（伺服器重開也不會歸零）
 * 每一筆是「某會員、某項目、某一天（台北時間）」
 * 加次數一律用帶條件的更新：上限、冷卻條件寫在 where 裡，同時送很多請求也不會多算
 */

export const taipeiDate = (date: Date = new Date()) =>
    new Intl.DateTimeFormat('zh-TW', { timeZone: 'Asia/Taipei', year: 'numeric', month: '2-digit', day: '2-digit' })
        .format(date).replace(/\//g, '-');

/* 確保今天這一筆存在（兩個請求同時建立時，其中一個撞到唯一鍵沒關係） */
const ensureRow = async (memberId: number, key: string, date: string) => {
    try {
        await prisma.dailyCounter.upsert({
            where: { member_id_key_date: { member_id: memberId, key, date } },
            update: {},
            create: { member_id: memberId, key, date },
        });
    } catch (error) {
        if (!(error instanceof Prisma.PrismaClientKnownRequestError && error.code === 'P2002')) throw error;
    }
};

export type AddResult = 'ok' | 'limit' | 'cooldown';

/**
 * 今天這個項目加 amount
 * @param limit 今天最多累計到多少（0 或不給 = 不限）
 * @param cooldownMs 距離上次動作至少要隔多久（不給 = 不檢查）
 */
export const addDaily = async (
    memberId: number, key: string, amount: number,
    { limit = 0, cooldownMs = 0 }: { limit?: number; cooldownMs?: number } = {}
): Promise<AddResult> => {
    const date = taipeiDate();
    await ensureRow(memberId, key, date);

    const now = new Date();
    const { count } = await prisma.dailyCounter.updateMany({
        where: {
            member_id: memberId, key, date,
            ...(limit > 0 ? { count: { lte: limit - amount } } : {}),
            ...(cooldownMs > 0 ? { OR: [{ last_at: null }, { last_at: { lte: new Date(now.getTime() - cooldownMs) } }] } : {}),
        },
        data: { count: { increment: amount }, last_at: now },
    });
    if (count > 0) return 'ok';

    // 沒加成功：看是冷卻還是額滿，讓呼叫的地方回對的訊息
    const row = await prisma.dailyCounter.findUnique({ where: { member_id_key_date: { member_id: memberId, key, date } } });
    if (limit > 0 && row && row.count + amount > limit) return 'limit';
    return 'cooldown';
};

/* 加次數沒過時，查還要等幾秒（顯示用） */
export const cooldownLeftSec = async (memberId: number, key: string, cooldownMs: number) => {
    const row = await prisma.dailyCounter.findUnique({ where: { member_id_key_date: { member_id: memberId, key, date: taipeiDate() } } });
    if (!row?.last_at) return 0;
    return Math.max(1, Math.ceil((cooldownMs - (Date.now() - row.last_at.getTime())) / 1000));
};

/* 今天這個項目目前累計多少 */
export const getDaily = async (memberId: number, key: string) => {
    const row = await prisma.dailyCounter.findUnique({ where: { member_id_key_date: { member_id: memberId, key, date: taipeiDate() } } });
    return row?.count ?? 0;
};

/* 每天清掉 7 天前的紀錄（排程呼叫） */
export const cleanupOldCounters = async () => {
    const weekAgo = taipeiDate(new Date(Date.now() - 7 * 24 * 60 * 60 * 1000));
    const { count } = await prisma.dailyCounter.deleteMany({ where: { date: { lt: weekAgo } } });
    return count;
};
