// hold_confirm.js
// Runs an action only after the button has been held down.

const HOLD_TO_CONFIRM_MS = 800;

function attachHoldToConfirm(element, onConfirm) {
    let timer = null;
    let start = null;

    const cancel = () => {
        clearTimeout(timer);
        timer = null;
        element.classList.remove("holding");
    };

    element.classList.add("hold-to-confirm");
    element.style.setProperty("--hold-ms", `${HOLD_TO_CONFIRM_MS}ms`);

    element.addEventListener("pointerdown", (event) => {
        if (window.menu_open || event.button !== 0) return;
        cancel();
        start = { x: event.clientX, y: event.clientY };
        element.classList.add("holding");
        timer = setTimeout(() => {
            cancel();
            onConfirm();
        }, HOLD_TO_CONFIRM_MS);
    });

    // Sliding the finger away cancels too.
    element.addEventListener("pointermove", (event) => {
        if (timer && Math.hypot(event.clientX - start.x, event.clientY - start.y) > 25) cancel();
    });

    ["pointerup", "pointerleave", "pointercancel"].forEach(type =>
        element.addEventListener(type, cancel));
    element.addEventListener("contextmenu", (event) => event.preventDefault());
}
