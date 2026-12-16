// Dynamic classic scripts also work when the user opens the folder with file://.
const nationalParts = new Map();
function loadNationalPart(key, data) {
  nationalParts.get(key).resolve(data);
}
function nationalPart(key) {
  if (!nationalParts.has(key)) {
    const entry = {};
    entry.pending = new Promise((resolve, reject) => {
      entry.resolve = resolve;
      entry.reject = reject;
    });
    nationalParts.set(key, entry);
    const script = document.createElement("script");
    script.src = "parts/" + encodeURIComponent(key) + ".js";
    script.onload = () => script.remove();
    script.onerror = () => {
      nationalParts.delete(key);
      script.remove();
      const message = "Could not open " + script.src + ". Keep the parts folder beside this page.";
      document.body.prepend(Object.assign(document.createElement("p"), {textContent: message}));
      entry.reject(new Error(message));
    };
    document.head.append(script);
  }
  return nationalParts.get(key).pending;
}
