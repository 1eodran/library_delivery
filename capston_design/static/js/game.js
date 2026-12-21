// 배달도서관 게임 요소 공통 스크립트
// - 티어·배지·도서관 건물 아이콘(SVG)
// - 포인트 알림(+50P)과 티어 상승·배지 획득 축하 팝업
// - 페이지를 이동해도 알림이 이어지도록 sessionStorage에 잠시 보관
const Game = (() => {
  const TIERS = {
    bronze: { name: "브론즈", colors: ["#e3a878", "#9c5f34"] },
    silver: { name: "실버", colors: ["#eef2f6", "#94a1ae"] },
    gold: { name: "골드", colors: ["#ffe27a", "#d9980f"] },
    platinum: { name: "플래티넘", colors: ["#a8f0e9", "#22a39c"] },
    diamond: { name: "다이아", colors: ["#d4c7ff", "#6a45e6"] },
  };

  // 도서관 레벨 단계 수. game.py의 LIBRARY_LEVELS 길이와 같게 맞춘다
  const MAX_BUILDING_LEVEL = 10;
  const LEVEL_COLORS = ["#9aa5b1", "#2ac1bc", "#4d8af0", "#8b5cf6", "#f5a524", "#ef4444", "#ec4899", "#4f46e5", "#d4a017", "url(#lvGrad)"];

  // 배지: 분류(아이콘·색)와 같은 분류 안에서의 단계(테두리 색)
  const BADGE_GROUPS = [
    { codes: ["first_record", "reader_10", "reader_30", "reader_50"], glyph: "book", color: "#2ac1bc" },
    { codes: ["explorer_3", "explorer_7", "explorer_all"], glyph: "pin", color: "#4d8af0" },
    { codes: ["streak_3", "streak_7", "streak_30"], glyph: "flame", color: "#f2683c" },
    { codes: ["liked_10", "liked_50"], glyph: "heart", color: "#ec4f86" },
    { codes: ["early_bird"], glyph: "sun", color: "#f5a524" },
    { codes: ["night_owl"], glyph: "moon", color: "#5b5fd6" },
    { codes: ["first_delivery"], glyph: "truck", color: "#22a39c" },
  ];
  const RING_COLORS = ["#d08b57", "#a9b4bf", "#e8b120", "#8b5cf6"];

  const GLYPHS = {
    book: '<path d="M5 6.5c2.3-1 4.7-1 7 .3v11c-2.3-1.3-4.7-1.3-7-.3zM19 6.5c-2.3-1-4.7-1-7 .3v11c2.3-1.3 4.7-1.3 7-.3z" fill="#fff"/>',
    pin: '<path d="M12 3.5a5.8 5.8 0 0 0-5.8 5.8c0 4.4 5.8 11.2 5.8 11.2s5.8-6.8 5.8-11.2A5.8 5.8 0 0 0 12 3.5zm0 8.2a2.4 2.4 0 1 1 0-4.8 2.4 2.4 0 0 1 0 4.8z" fill="#fff"/>',
    flame: '<path d="M12.4 3c.6 3 3.9 4.9 3.9 9.2a4.3 4.3 0 0 1-8.6 0c0-2 .9-3.3 2-4.3.1 1.6.8 2.7 1.9 3 0-3-.8-5.1.8-7.9z" fill="#fff"/>',
    heart: '<path d="M12 19.5s-7-4.4-7-9.6A3.9 3.9 0 0 1 12 7.6a3.9 3.9 0 0 1 7 2.3c0 5.2-7 9.6-7 9.6z" fill="#fff"/>',
    sun: '<circle cx="12" cy="12" r="3.6" fill="#fff"/><g stroke="#fff" stroke-width="1.8" stroke-linecap="round"><path d="M12 4v2M12 18v2M4 12h2M18 12h2M6.3 6.3l1.4 1.4M16.3 16.3l1.4 1.4M6.3 17.7l1.4-1.4M16.3 7.7l1.4-1.4"/></g>',
    moon: '<path d="M14.5 4.5a7.5 7.5 0 1 0 5 12.6 6.3 6.3 0 0 1-5-12.6z" fill="#fff"/>',
    truck: '<path d="M3.5 7h10v8h-10zM13.5 10h3.6l2.4 2.6V15h-6z" fill="#fff"/><circle cx="7" cy="16.3" r="1.7" fill="#fff"/><circle cx="16.5" cy="16.3" r="1.7" fill="#fff"/>',
    lock: '<path d="M8.5 11V9a3.5 3.5 0 0 1 7 0v2" fill="none" stroke="#fff" stroke-width="1.8"/><rect x="7" y="11" width="10" height="7.5" rx="1.6" fill="#fff"/>',
  };

  let uid = 0;
  const nextId = (prefix) => `${prefix}${++uid}`;

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => (
      { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
    ));
  }

  // ---------- 아이콘 ----------
  function tierIcon(code, size = 24) {
    const tier = TIERS[code] || TIERS.bronze;
    const g = nextId("tg");
    const sparkle = code === "diamond"
      ? '<path d="M19.5 3.5l.7 1.6 1.6.7-1.6.7-.7 1.6-.7-1.6-1.6-.7 1.6-.7z" fill="#fff"/>'
      : "";
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" role="img" aria-label="${tier.name}">
      <defs><linearGradient id="${g}" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" stop-color="${tier.colors[0]}"/><stop offset="1" stop-color="${tier.colors[1]}"/>
      </linearGradient></defs>
      <path d="M12 1.8l8.2 3.1v6.3c0 5.1-3.5 9.2-8.2 11-4.7-1.8-8.2-5.9-8.2-11V4.9z" fill="url(#${g})" stroke="rgba(0,0,0,.18)" stroke-width=".8"/>
      <path d="M7.2 8.6c1.6-.7 3.2-.7 4.8.2v7c-1.6-.9-3.2-.9-4.8-.2zM16.8 8.6c-1.6-.7-3.2-.7-4.8.2v7c1.6-.9 3.2-.9 4.8-.2z" fill="#fff" opacity=".95"/>
      ${sparkle}
    </svg>`;
  }

  function badgeIcon(code, earned = true, size = 48) {
    const group = BADGE_GROUPS.find((g) => g.codes.includes(code)) || BADGE_GROUPS[0];
    const stage = group.codes.length === 1 ? 1 : group.codes.indexOf(code);
    const ring = earned ? RING_COLORS[Math.min(stage, RING_COLORS.length - 1)] : "#c9ced4";
    const fill = earned ? group.color : "#dfe3e8";
    const glyph = earned ? GLYPHS[group.glyph] : GLYPHS.lock;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" role="img">
      <circle cx="12" cy="12" r="11.2" fill="${ring}"/>
      <circle cx="12" cy="12" r="9" fill="${fill}"/>
      <g transform="translate(3.6 3.6) scale(.7)">${glyph}</g>
    </svg>`;
  }

  // 도서관을 키우는 게임처럼, 레벨이 오를수록 건물이 커지고 장식이 늘어난다
  // Lv1~5 층이 1칸씩 높아짐(Lv4 깃발, Lv5 왕관) → Lv6 양옆 별관 → Lv7 돔 지붕 → Lv8 별관 깃발
  // → Lv9 반짝이는 별 → Lv10 무지개빛 건물과 빛무리. Lv11부터 더 만들려면 여기에 장식을 추가한다
  function buildingIcon(level = 1, size = 48) {
    level = Math.max(1, Math.min(MAX_BUILDING_LEVEL, level));
    const color = LEVEL_COLORS[level - 1];
    const floors = Math.min(level, 5);
    const wings = level >= 6;
    const width = wings ? 26 : 20 + level * 4;
    const x = (48 - width) / 2;
    const floorH = 5;
    const baseY = 44;
    const top = baseY - floors * floorH;
    const cx = 24;
    const windowsOf = (wx0, w, y) => {
      let out = "";
      const n = Math.max(1, Math.floor(w / 7));
      for (let i = 0; i < n; i++) {
        const wx = wx0 + 3 + i * ((w - 6) / n) + ((w - 6) / n - 3) / 2;
        out += `<rect x="${wx}" y="${y + 1.4}" width="3" height="2.2" rx=".5" fill="#fff" opacity=".85"/>`;
      }
      return out;
    };
    let body = "";
    for (let i = 0; i < floors; i++) {
      const y = baseY - (i + 1) * floorH;
      body += `<rect x="${x}" y="${y}" width="${width}" height="${floorH}" fill="${color}" stroke="#fff" stroke-width=".8"/>${windowsOf(x, width, y)}`;
    }
    // 별관 (Lv6~): 본관 양옆, 본관보다 두 층 낮다
    let wingSvg = "";
    let wingTop = baseY;
    if (wings) {
      const wingFloors = floors - 2;
      const wingW = 9;
      wingTop = baseY - wingFloors * floorH;
      for (const wx of [x - wingW, x + width]) {
        for (let i = 0; i < wingFloors; i++) {
          const y = baseY - (i + 1) * floorH;
          wingSvg += `<rect x="${wx}" y="${y}" width="${wingW}" height="${floorH}" fill="${color}" stroke="#fff" stroke-width=".8"/>${windowsOf(wx, wingW, y)}`;
        }
        wingSvg += `<path d="M${wx - 1.5} ${wingTop} L${wx + wingW / 2} ${wingTop - 5} L${wx + wingW + 1.5} ${wingTop}z" fill="${color}" stroke="#fff" stroke-width=".8"/>`;
      }
    }
    // 지붕: Lv7부터 돔
    const roof = level >= 7
      ? `<path d="M${x - 1} ${top} a${width / 2 + 1} 9 0 0 1 ${width + 2} 0z" fill="${color}" stroke="#fff" stroke-width="1"/>`
      : `<path d="M${x - 3} ${top} L${cx} ${top - 9} L${x + width + 3} ${top}z" fill="${color}" stroke="#fff" stroke-width="1"/>`;
    const apex = top - 9; // 지붕(삼각·돔) 꼭대기
    const door = `<rect x="21.5" y="${baseY - 5}" width="5" height="5" rx="1" fill="#fff"/>`;
    const flagAt = (fx, fy) => `<path d="M${fx} ${fy}v-7" stroke="#555" stroke-width="1"/><path d="M${fx} ${fy - 7}l5 1.6-5 1.6z" fill="#f2683c"/>`;
    let flags = "";
    if (level >= 4 && level < 7) flags = `<path d="M${cx} ${apex}v-8" stroke="#555" stroke-width="1"/><path d="M${cx} ${apex - 8}l6 2-6 2z" fill="#f2683c"/>`;
    if (level >= 7 && level < 10) flags = `<path d="M${cx} ${apex}v-6" stroke="#555" stroke-width="1"/><path d="M${cx} ${apex - 6}l5 1.6-5 1.6z" fill="#f2683c"/>`;
    if (level >= 8) flags += flagAt(x - 4.5, wingTop - 5) + flagAt(x + width + 4.5, wingTop - 5);
    // 왕관 (Lv5, Lv10): 지붕 꼭대기 위에
    const crownY = apex;
    const crown = level === 5 || level === 10
      ? `<path d="M${cx - 7} ${crownY - 1}l2.3 3 2.4-4 2.3 4 2.4-4 2.3 4 2.3-3-1 5h-12z" transform="translate(0 ${level === 5 ? -2 : -3})" fill="#f5c518" stroke="#b8860b" stroke-width=".6"/>`
      : "";
    // 반짝이는 별 (Lv9~)
    const sparkle = (sx, sy, r) => `<path d="M${sx} ${sy - r}L${sx + r * .3} ${sy - r * .3}L${sx + r} ${sy}L${sx + r * .3} ${sy + r * .3}L${sx} ${sy + r}L${sx - r * .3} ${sy + r * .3}L${sx - r} ${sy}L${sx - r * .3} ${sy - r * .3}z" fill="#ffd54a"/>`;
    const stars = level >= 9 ? sparkle(6, 12, 3.2) + sparkle(42, 10, 2.6) + sparkle(40, 24, 1.8) : "";
    const aura = level >= 10 ? `<circle cx="24" cy="22" r="22" fill="url(#lvAura)"/>` : "";
    const defs = level >= 10
      ? `<defs><linearGradient id="lvGrad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f43f5e"/><stop offset=".35" stop-color="#f59e0b"/><stop offset=".65" stop-color="#22c55e"/><stop offset="1" stop-color="#6366f1"/></linearGradient><radialGradient id="lvAura"><stop offset=".55" stop-color="#ffe9a8" stop-opacity=".9"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient></defs>`
      : "";
    const label = level >= 7 ? top - 2 : top - 1.5;
    return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 48 48" role="img" aria-label="Lv${level}">
      ${defs}${aura}
      <ellipse cx="24" cy="45" rx="${(wings ? width + 18 : width) / 2 + 3}" ry="2.2" fill="rgba(0,0,0,.18)"/>
      ${stars}${crown}${flags}${wingSvg}${roof}${body}${door}
      <text x="24" y="${label}" text-anchor="middle" font-size="5" font-weight="bold" fill="#fff">Lv${level}</text>
    </svg>`;
  }

  function svgDataUri(svg) {
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  // data-tier / data-badge / data-building 속성이 있는 요소에 아이콘을 채운다
  function hydrate(root = document) {
    root.querySelectorAll("[data-tier]").forEach((el) => {
      el.innerHTML = tierIcon(el.dataset.tier, Number(el.dataset.size) || 24);
    });
    root.querySelectorAll("[data-badge]").forEach((el) => {
      el.innerHTML = badgeIcon(el.dataset.badge, el.dataset.earned !== "false", Number(el.dataset.size) || 48);
    });
    root.querySelectorAll("[data-building]").forEach((el) => {
      el.innerHTML = buildingIcon(Number(el.dataset.building), Number(el.dataset.size) || 48);
    });
  }

  // ---------- 포인트 알림 ----------
  function toastHost() {
    let host = document.getElementById("game-toasts");
    if (!host) {
      host = document.createElement("div");
      host.id = "game-toasts";
      host.setAttribute("aria-live", "polite");
      document.body.appendChild(host);
    }
    return host;
  }

  function toast(text, kind = "points", delay = 0) {
    setTimeout(() => {
      const el = document.createElement("div");
      el.className = `game-toast ${kind}`;
      el.innerHTML = text;
      toastHost().appendChild(el);
      requestAnimationFrame(() => el.classList.add("show"));
      setTimeout(() => {
        el.classList.remove("show");
        setTimeout(() => el.remove(), 300);
      }, 3200);
    }, delay);
  }

  // ---------- 축하 팝업 (티어 상승·배지 획득) ----------
  const modalQueue = [];
  let modalOpen = false;

  function openNextModal() {
    if (modalOpen || modalQueue.length === 0) return;
    modalOpen = true;
    const { icon, title, desc } = modalQueue.shift();
    const overlay = document.createElement("div");
    overlay.className = "game-modal";
    overlay.innerHTML = `
      <div class="game-modal-card" role="dialog" aria-modal="true">
        <div class="game-confetti" aria-hidden="true">${"<i></i>".repeat(14)}</div>
        <div class="game-modal-icon">${icon}</div>
        <h3>${escapeHtml(title)}</h3>
        <p>${escapeHtml(desc)}</p>
        <button type="button">확인</button>
      </div>`;
    const close = () => {
      overlay.classList.remove("show");
      setTimeout(() => {
        overlay.remove();
        modalOpen = false;
        openNextModal();
      }, 200);
    };
    overlay.querySelector("button").addEventListener("click", close);
    overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });
    document.body.appendChild(overlay);
    requestAnimationFrame(() => overlay.classList.add("show"));
    overlay.querySelector("button").focus();
  }

  // 서버 응답(rewards, notices, new_badges, tier_up)을 화면에 보여준다
  function show(result) {
    if (!result) return;
    (result.rewards || []).forEach((r, i) => {
      toast(`<b>+${r.points}P</b> ${escapeHtml(r.label)}`, "points", i * 450);
    });
    const offset = (result.rewards || []).length * 450;
    (result.notices || []).forEach((n, i) => toast(escapeHtml(n), "notice", offset + i * 450));

    if (result.tier_up) {
      modalQueue.push({
        icon: tierIcon(result.tier_up.code, 96),
        title: `${result.tier_up.name} 달성!`,
        desc: `누적 ${result.total_points.toLocaleString()}P. ${result.tier_up.next ? `다음 티어 ${result.tier_up.next.name}까지 ${result.tier_up.to_next.toLocaleString()}P` : "최고 티어에 도달했어요."}`,
      });
    }
    (result.new_badges || []).forEach((b) => {
      modalQueue.push({ icon: badgeIcon(b.code, true, 96), title: `배지 획득: ${b.name}`, desc: b.desc });
    });
    setTimeout(openNextModal, offset + 300);
  }

  // 다음 페이지에서 보여주도록 보관 (보관할 수 없으면 바로 보여준다)
  function queue(result) {
    try {
      const pending = JSON.parse(sessionStorage.getItem("game_pending") || "[]");
      pending.push(result);
      sessionStorage.setItem("game_pending", JSON.stringify(pending));
    } catch (e) {
      show(result);
    }
  }

  function flush() {
    let pending = [];
    try {
      pending = JSON.parse(sessionStorage.getItem("game_pending") || "[]");
      sessionStorage.removeItem("game_pending");
    } catch (e) {
      return;
    }
    pending.forEach(show);
  }

  // ---------- 상단 내 정보 칩 ----------
  async function renderChip(el) {
    const userId = sessionStorage.getItem("user_id");
    if (!el || !/^\d+$/.test(userId || "")) return;
    try {
      const res = await fetch(`/api/me?user_id=${userId}`);
      if (!res.ok) return;
      const me = await res.json();
      el.innerHTML = `
        <span class="chip-tier">${tierIcon(me.tier.code, 22)}</span>
        <span class="chip-points">${me.total_points.toLocaleString()}P</span>
        <span class="chip-streak ${me.active_today ? "on" : ""}" title="연속 활동">
          <svg width="14" height="14" viewBox="0 0 24 24">${GLYPHS.flame.replace('fill="#fff"', 'fill="currentColor"')}</svg>${me.streak}
        </span>`;
      el.href = `/profile?user_id=${userId}`;
      el.hidden = false;
    } catch (e) {
      // 칩은 보조 정보라 실패해도 화면은 그대로 둔다
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    hydrate();
    flush();
  });

  // 목록을 pageSize개씩 나눠 보여 준다. rows: 모든 항목(DOM), pager: 이전/다음 버튼을 넣을 요소
  // 돌려주는 update(matches)는 검색어에 맞는 항목만 추려 첫 페이지부터 다시 보여 주고, 맞는 개수를 돌려준다
  function paginate({ rows, pager, pageSize = 10 }) {
    let matched = rows;
    let page = 0;
    function render() {
      const pages = Math.max(1, Math.ceil(matched.length / pageSize));
      page = Math.min(page, pages - 1);
      rows.forEach((row) => { row.hidden = true; });
      matched.slice(page * pageSize, (page + 1) * pageSize).forEach((row) => { row.hidden = false; });
      pager.hidden = pages <= 1;
      pager.innerHTML = `<button type="button" ${page === 0 ? "disabled" : ""} data-step="-1">이전</button>
        <span><b>${page + 1}</b> / ${pages}</span>
        <button type="button" ${page >= pages - 1 ? "disabled" : ""} data-step="1">다음</button>`;
    }
    pager.addEventListener("click", (e) => {
      const step = Number(e.target.dataset.step);
      if (!step) return;
      page += step;
      render();
      pager.closest("section, .card-box, .card")?.scrollIntoView({ block: "start", behavior: "smooth" });
    });
    render();
    return function update(matches = () => true) {
      matched = rows.filter(matches);
      page = 0;
      render();
      return matched.length;
    };
  }

  return { tierIcon, badgeIcon, buildingIcon, svgDataUri, hydrate, show, queue, toast, renderChip, escapeHtml, paginate, TIERS };
})();
