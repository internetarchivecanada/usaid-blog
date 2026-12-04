#!/bin/sh
# Write the search index into public/pagefind/, then remove the parts of Pagefind this site does not use
# (its ready-made search boxes and its highlighter). The pages use only pagefind.js, through search.js.
set -e
cd "$(dirname "$0")/.."
npx -y pagefind@1.6.0 --site public
rm -f public/pagefind/pagefind-ui.js public/pagefind/pagefind-ui.css \
      public/pagefind/pagefind-modular-ui.js public/pagefind/pagefind-modular-ui.css \
      public/pagefind/pagefind-component-ui.js public/pagefind/pagefind-component-ui.css \
      public/pagefind/pagefind-highlight.js
ls public/pagefind
