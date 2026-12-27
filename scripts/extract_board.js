// Paste into the browser console on the game page.
// Prints the board in the format of board_cache.py and copies it.

// NOTE: this is the ONLY script wrote by ai.
// i am ok with this because the point of this repo 
// is for the actual solver and the logic behind it
// not how i get the data
(() => {
    const rgb = (el) => (getComputedStyle(el).backgroundColor.match(/[\d.]+/g) || []).map(Number);

    // Tiles are colorful, roughly square elements. The page behind them is not
    const tiles = [...document.querySelectorAll("body *")].flatMap((el) => {
        const [r, g, b, a = 1] = rgb(el);
        if (r === undefined || a === 0 || Math.max(r, g, b) - Math.min(r, g, b) <= 40) return [];
        const box = el.getBoundingClientRect();
        if (box.width < 20 || Math.abs(box.width - box.height) > box.width * 0.1) return [];
        return [{ color: [r, g, b], box }];
    });

    // The board is the biggest set of same-sized tiles that makes a square grid
    const bySize = Object.values(Object.groupBy(tiles, (t) => Math.round(t.box.width)));
    const board = bySize
        .filter((group) => group.length >= 16 && Number.isInteger(Math.sqrt(group.length)))
        .sort((a, b) => b.length - a.length)[0];
    if (!board) {
        console.error("No board found. Tiles per size:", bySize.map((g) => g.length));
        return;
    }

    const size = Math.sqrt(board.length);
    board.sort((a, b) => a.box.top - b.box.top);

    // Number the colors in the order they appear, like board_gen.py does
    const palette = [];
    const rows = [];
    for (let i = 0; i < size; i++) {
        const row = board.slice(i * size, (i + 1) * size).sort((a, b) => a.box.left - b.box.left);
        rows.push(row.map(({ color }) => {
            let id = palette.findIndex((known) => Math.hypot(...known.map((v, c) => v - color[c])) < 20);
            if (id === -1) id = palette.push(color) - 1;
            return id;
        }));
    }

    const text = "[\n" + rows.map((row) => `    [${row.join(", ")}],`).join("\n") + "\n]\n";
    console.log(text);
    if (typeof copy === "function") copy(text); // console-only helper
})();
