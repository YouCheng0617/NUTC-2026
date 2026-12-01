/* 資料庫 Int 欄位的上限 (32 位元有號整數) */
const MAX_INT = 2147483647;

/* 檢查是否為合法的資料庫 ID：1 ~ 2147483647 的整數 */
export const isValidId = (value: unknown): value is number => {
    return typeof value === "number" && Number.isInteger(value) && value > 0 && value <= MAX_INT;
}

/* 解析分頁/筆數參數：不合法時用預設值，太大時限制在 max */
export const parseLimit = (value: unknown, fallback: number, max: number): number => {
    const num = Number(value);
    if (!Number.isInteger(num) || num <= 0) return fallback;
    return Math.min(num, max);
}

/*
 * 密碼規則：8～16 字元，要有大寫和小寫英文（跟前端註冊頁 login.html 的規則一樣）
 * 前端擋過還是要在後端再檢查一次，不然直接呼叫 API 就能設成「1」這種密碼
 * 回傳錯誤訊息；合格時回傳 null
 */
export const PASSWORD_RULE_MESSAGE = "密碼格式錯誤！請設定 8~16 字元，且必須包含大小寫英文。";
export const checkPassword = (password: unknown): string | null => {
    if (typeof password !== "string") return PASSWORD_RULE_MESSAGE;
    return /^(?=.*[a-z])(?=.*[A-Z]).{8,16}$/.test(password) ? null : PASSWORD_RULE_MESSAGE;
}

/*
 * 名字、自介的長度上限（跟前端個人頁編輯欄位的 maxlength 一樣）
 * 回傳錯誤訊息；沒問題時回傳 null。undefined 代表這次沒有要改，直接通過
 */
export const NAME_MAX = 30;
export const BIO_MAX = 500;
export const checkProfileText = (fields: { name?: unknown; bio?: unknown; blood_type?: unknown }, requireName = false): string | null => {
    const { name, bio, blood_type } = fields;
    if (name !== undefined || requireName) {
        if (typeof name !== "string" || name.trim() === "") return "名字不能空白";
        if (Array.from(name).length > NAME_MAX) return `名字最多 ${NAME_MAX} 個字`;
    }
    if (bio !== undefined && bio !== null) {
        if (typeof bio !== "string") return "自介格式錯誤";
        if (Array.from(bio).length > BIO_MAX) return `自介最多 ${BIO_MAX} 個字`;
    }
    if (blood_type !== undefined && blood_type !== null) {
        if (typeof blood_type !== "string" || blood_type.length > 10) return "血型格式錯誤";
    }
    return null;
}
