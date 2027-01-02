/**
 * ResumeMatchFX — Clean Cards Pinch Deck Helper
 */
window.ResumeMatchFX = (() => {
  function applyPinchSpread(stage, spreadPx) {
    if (!stage) return;
    const cards = stage.querySelectorAll(".pinch-card");
    const mid = (cards.length - 1) / 2;
    cards.forEach((card, idx) => {
      const offset = idx - mid;
      const rot = spreadPx < 0 ? offset * 2.2 : offset * 0.6;
      card.style.marginLeft = idx === 0 ? "0px" : `${spreadPx}px`;
      card.style.transform = `rotate(${rot}deg)`;
      card.style.zIndex = String(idx + 1);
    });
  }

  return { applyPinchSpread };
})();
