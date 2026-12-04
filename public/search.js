// Search page: asks the Pagefind index that ships with this site. The words come from ?q= in the address,
// so every search has its own address and the form works as a plain GET form.
const here = document.currentScript.src;
const box = document.getElementById("q");
const status = document.getElementById("status");
const list = document.getElementById("results");
const more = document.getElementById("more");
const q = (new URLSearchParams(location.search).get("q") || "").trim();
const STEP = 20;

function excerpt(p, text) {
  // Pagefind marks the matched words with <mark>; build the nodes by hand so nothing else is read as HTML.
  const doc = new DOMParser().parseFromString("<p>" + text + "</p>", "text/html");
  for (const node of doc.body.firstChild.childNodes) {
    if (node.nodeName === "MARK") {
      const m = document.createElement("mark");
      m.textContent = node.textContent;
      p.append(m);
    } else {
      p.append(document.createTextNode(node.textContent));
    }
  }
}

async function run() {
  if (!q) return;
  box.value = q;
  status.textContent = "Searching…";
  let found;
  try {
    const pagefind = await import(new URL("pagefind/pagefind.js", here).href);
    found = await pagefind.search(q);
  } catch (err) {
    status.textContent = "The search could not be run. Please try again.";
    return;
  }
  const n = found.results.length;
  status.textContent = n === 0 ? "Nothing found for “" + q + "”." : n + (n === 1 ? " result" : " results") + " for “" + q + "”.";
  let shown = 0;
  async function show() {
    const batch = await Promise.all(found.results.slice(shown, shown + STEP).map((r) => r.data()));
    for (const d of batch) {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = d.url;
      a.textContent = (d.meta && d.meta.title) || d.url;
      const p = document.createElement("p");
      excerpt(p, d.excerpt || "");
      li.append(a, p);
      list.append(li);
    }
    shown += batch.length;
    more.hidden = shown >= n;
  }
  more.addEventListener("click", show);
  await show();
}
run();
