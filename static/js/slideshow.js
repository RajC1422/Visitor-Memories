(() => {
  const stage = document.getElementById("slideshow");
  const count = document.getElementById("slide-count");
  const visitor = document.getElementById("visitor-name");
  let slides = [];
  let current = 0;
  let lastIds = "";

  function showCurrent() {
    if (!slides.length) {
      stage.innerHTML = '<div class="empty-state"><h2>Waiting for memories</h2><p>Uploaded photos will appear here automatically.</p></div>';
      count.textContent = "0 photos";
      visitor.textContent = "Welcome";
      return;
    }
    const slide = slides[current];
    stage.innerHTML = "";
    const image = document.createElement("img");
    image.className = "slide-image";
    image.src = slide.url;
    image.alt = "Photo shared by " + slide.name;
    const caption = document.createElement("div");
    caption.className = "slide-caption";
    caption.textContent = "Shared by " + slide.name;
    stage.append(image, caption);
    count.textContent = `${current + 1} / ${slides.length}`;
    visitor.textContent = `A memory from ${slide.name}`;
  }

  async function refresh() {
    try {
      const response = await fetch("/api/slides", { cache: "no-store" });
      if (!response.ok) throw new Error("Could not load slides");
      const incoming = await response.json();
      const ids = incoming.map(item => item.id).join(",");
      if (ids !== lastIds) {
        slides = incoming;
        lastIds = ids;
        current = slides.length ? current % slides.length : 0;
        showCurrent();
      }
    } catch (error) {
      console.error(error);
    }
  }

  refresh();
  setInterval(refresh, 4000);
  setInterval(() => {
    if (slides.length) {
      current = (current + 1) % slides.length;
      showCurrent();
    }
  }, (window.SLIDE_SECONDS || 6) * 1000);
})();
