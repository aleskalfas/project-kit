export function drawWhenSeen(part) {
  const seen = new IntersectionObserver((entries) => {
    if (entries.some((entry) => entry.isIntersecting)) {
      part.classList.add("drawn");
      seen.disconnect();
    }
  });
  seen.observe(part);
}
