/* 🌐 後端網址（全站共用，只在這裡改）
 * 每一頁都要在 <head> 最前面、server-status.js 之前載入這支。
 * 其他 JS 直接用 API_BASE_URL，不要再自己宣告同名的 const，不然整支程式會報錯不執行。
 */
const API_BASE_URL = "https://api.drift-bottles.xyz";

/* 🛡️ 防點擊劫持：網站被別人用 iframe 嵌進他們的頁面時，整頁不顯示並試著跳回本站
 * GitHub Pages 沒辦法設定 X-Frame-Options 之類的安全標頭，所以用這段 JS 代替
 * 本站自己沒有任何頁面放在 iframe 裡，不會影響正常使用
 */
if (window.top !== window.self) {
  document.documentElement.style.display = "none";
  try { window.top.location = window.self.location.href; } catch (e) { /* 對方禁止跳轉時，至少畫面是空白的，點不到任何按鈕 */ }
}
