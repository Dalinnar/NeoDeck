
// Button Factory
class ButtonFactory {
  static registry = {};
  static widgets = {}; // "#..." command -> class, see touch_buttons.js

  static register(type, classRef) {
    this.registry[type] = classRef;
  }

  static createButton(buttonData, index) {

    // 1) Si el plugin registró un botón personalizado:
    if (buttonData.type && this.registry[buttonData.type]) {
      return new this.registry[buttonData.type](buttonData, index);
    }

    // 2) Botones internos del sistema:
    if (this.widgets[buttonData.command]) {
      return new this.widgets[buttonData.command](buttonData, index);
    }

    if (buttonData.custom_generator) {
      return new CustomButton(buttonData, index);
    }

    if (buttonData.command === "__multiaction__") {
      return new MultiActionButton(buttonData, index);
    }

    if (buttonData.command === "#monitor") {
      return new MonitorButton(buttonData, index);
    }

    if (buttonData.command === "#scrollpad" || buttonData.type === "scrollpad") {
      return new ScrollPadButton(buttonData, index);
    }

    if (buttonData.command && buttonData.command.startsWith("!")) {
      return new SliderButton(buttonData, index);
    }

    // 3) Botón por defecto:
    return new BaseButton(buttonData, index);
  }
}
window.ButtonFactory = ButtonFactory; // importante para plugins

// Refuses a move or resize that would overlap another button, so editing never
// pushes the rest of the layout around.
class NoOverlapEngine extends GridStack.Engine {
  moveNodeCheck(node, o) {
    const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
    const w = clamp(o.w ?? node.w, 1, this.column);
    const h = clamp(o.h ?? node.h, 1, this.maxRow);
    const area = {
      x: clamp(o.x ?? node.x, 0, this.column - w),
      y: clamp(o.y ?? node.y, 0, this.maxRow - h),
      w, h,
    };
    return this.collide(node, area) ? false : super.moveNodeCheck(node, o);
  }
}

// pages.json positions are 1-based with exclusive ends; GridStack's are
// 0-based with sizes. Generated folders send end == start, meaning one cell.
function toWidget(button) {
  return {
    x: button.column - 1,
    y: button.row - 1,
    w: Math.max(1, (button.endcolumn ?? button.column) - button.column),
    h: Math.max(1, (button.endrow ?? button.row) - button.row),
  };
}

function toPosition({ x, y, w, h }) {
  return { column: x + 1, row: y + 1, endcolumn: x + 1 + w, endrow: y + 1 + h };
}

// Swaps rows and columns, for a grid shown flipped on a screen held upright.
// Applying it twice gives the original back.
function flipAxes({ x, y, w, h }) {
  return { x: y, y: x, w: h, h: w };
}

// Grid Manager class
class GridManager {
  constructor() {
    this.buttons = []; // instances currently on screen
    this.grid = null;
    this.rows = 0;
    this.sizeObserver = null;
    this.flipped = false; // rows and columns swapped to fit a portrait screen
    this.pageData = null;
    window.addEventListener("resize", () => this.reflow());
  }

  // Flip only an upright screen, and only if the buttons get bigger.
  shouldFlip(pageData) {
    const { innerWidth: width, innerHeight: height } = window;
    if (document.body.dataset.portrait !== "flip" || height <= width) return false;
    const rows = Number(pageData.rows);
    const cols = Number(pageData.columns);
    return Math.min(width / rows, height / cols) > Math.min(width / cols, height / rows);
  }

  // Draw again if turning the screen (or the setting) changed the direction.
  // An on-screen keyboard also resizes the window, so typing is left alone.
  reflow() {
    const typing = document.activeElement?.matches("input, textarea");
    if (!this.pageData || typing || this.shouldFlip(this.pageData) === this.flipped) return;
    this.updateGrid(this.pageData);
  }

  updateGrid(pageData) {
    this.pageData = pageData;
    this.flipped = this.shouldFlip(pageData);
    this.setupBackground(pageData);
    this.setupGridContainer(pageData);
    this.createButtons(pageData);
    this.setupAdditionalFeatures();
  }

  setupBackground(pageData) {
    const main_container = document.querySelector(".main-container");
    if (pageData.background) {
      main_container.style.background = pageData.background;
    }
    main_container.style.backgroundImage = "";
    if (pageData.background_img) {
      Object.assign(main_container.style, {
        backgroundImage: `url(${pageData.background_img})`,
        backgroundRepeat: "no-repeat",
        backgroundSize: "cover",
        backgroundPosition: "center"
      });
    }
  }

  setupGridContainer(pageData) {
    const container = document.querySelector(".buttons-container");
    if (!container) return;

    document.querySelector(".radial-menu")?.remove();
    this.grid?.destroy(false);
    this.grid = null;
    container.innerHTML = "";
    this.buttons = [];

    let rows = Number(pageData.rows);
    let cols = Number(pageData.columns);
    if (!rows || !cols) return;
    if (this.flipped) [rows, cols] = [cols, rows];

    this.rows = rows;
    container.style.aspectRatio = `${cols} / ${rows}`;
    // Normally the grid stretches to the screen. With square_cells, and on an
    // upright screen, it shrinks instead, so the cells stay square.
    const portrait = window.innerHeight > window.innerWidth;
    container.style.width = pageData.square_cells || portrait
      ? `min(98vw, calc(98dvh * ${cols} / ${rows}))`
      : "";
    container.style.setProperty("--columns", cols);

    const element = document.createElement("div");
    element.classList.add("grid-stack");
    container.appendChild(element);

    this.grid = GridStack.init({
      column: cols,
      minRow: rows,
      maxRow: rows,
      mode: "float",
      margin: 4,
      cellHeight: this._cellHeight(container),
      staticGrid: true, // editable only while the menu is open
      animate: false,
      alwaysShowResizeHandle: true,
      // no top handles: the edit and delete icons sit in those corners
      resizable: { handles: "e,se,s,sw,w" },
      draggable: { cancel: ".edit-btn, .delete-btn" },
      engineClass: NoOverlapEngine,
    }, element);

    // Rows always divide the container's height, whatever the screen does.
    if (!this.sizeObserver) {
      this.sizeObserver = new ResizeObserver(() => {
        this.grid?.cellHeight(this._cellHeight(container));
      });
      this.sizeObserver.observe(container);
    }
  }

  _cellHeight(container) {
    return Math.max(1, container.clientHeight / this.rows);
  }

  createButtons(pageData) {
    const container = document.querySelector(".buttons-container");
    if (!container || !this.grid) return;

    if (pageData.buttons.length === 0) {
      const hint = document.createElement("div");
      hint.className = "empty-grid-hint";
      hint.innerHTML = getTranslation("EMPTY_GRID_HINT")
      Object.assign(hint.style, {
        position: "absolute",
        top: "50%",
        left: "50%",
        transform: "translate(-50%, -50%)",
        color: "rgba(255,255,255,0.5)",
        fontSize: "1.5rem",
        textAlign: "center",
        pointerEvents: "none",
        background: "none",
        zIndex: "1"
      });
      container.appendChild(hint);
    }

    pageData.buttons.forEach((buttonData, index) => {
      const button = ButtonFactory.createButton(buttonData, index);
      const element = button.createElement();
      if (!element) return;

      const item = document.createElement("div");
      item.classList.add("grid-stack-item");
      const content = document.createElement("div");
      content.classList.add("grid-stack-item-content");
      content.appendChild(element);
      item.appendChild(content);
      item.buttonData = buttonData;

      this.buttons.push(button);
      const widget = toWidget(buttonData);
      this.grid.makeWidget(item, this.flipped ? flipAxes(widget) : widget);
    });

    // GridStack may shift buttons that overlap or fall outside the grid.
    // Remember where each was drawn so only the user's changes are saved.
    this.grid.engine.nodes.forEach(node => {
      node.el.drawnAt = this._positionKey(node);
    });
    this.grid.on("change", () => this.saveLayout());
  }

  _positionKey({ x, y, w, h }) {
    return [x, y, w, h].join();
  }

  saveLayout() {
    if (deckNav.isDynamic()) return;

    const moved = this.grid.engine.nodes.filter(
      node => this._positionKey(node) !== node.el.drawnAt);
    if (!moved.length) return;

    moved.forEach(node => {
      Object.assign(node.el.buttonData, toPosition(this.flipped ? flipAxes(node) : node));
      node.el.drawnAt = this._positionKey(node);
    });

    // Re-rendering also rebuilds sliders, whose shape depends on their size.
    const name = window.folder_name;
    uploadFolderData(name, window.folder_data)
      .then(result => deckNav.showPage(name, result.folder))
      .catch(error => console.error("Error saving the layout:", error));
  }

  setEditable(editable) {
    if (!this.grid) return;
    this.grid.setStatic(!editable);
    this.grid.el.classList.toggle("grid-editing", editable);
  }

  // The empty cell under a screen position, as saved coordinates, or null.
  getEmptyCell(clientX, clientY) {
    if (!this.grid) return null;
    const box = this.grid.el.getBoundingClientRect();
    const x = Math.floor((clientX - box.left) / (box.width / this.grid.getColumn()));
    const y = Math.floor((clientY - box.top) / (box.height / this.rows));
    const inside = x >= 0 && y >= 0 && x < this.grid.getColumn() && y < this.rows;
    if (!inside || !this.grid.isAreaEmpty(x, y, 1, 1)) return null;
    const cell = this.flipped ? { x: y, y: x } : { x, y };
    return { column: cell.x + 1, row: cell.y + 1 };
  }

  setupAdditionalFeatures() {
    toggle_buttons_edition();
  }
}


// A label in nearly the same color as its tile is drawn black or white instead.
function readableText(text, background) {
  const luminance = (hex) => {
    const match = /^#([0-9a-f]{6})$/i.exec(hex ?? "");
    if (!match) return null;
    const [r, g, b] = [0, 2, 4].map(i => {
      const c = parseInt(match[1].slice(i, i + 2), 16) / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const [a, b] = [luminance(text), luminance(background)];
  if (a === null || b === null) return text ?? "";
  const contrast = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  if (contrast >= 2) return text;
  return b > 0.3 ? "#111111" : "#ffffff";
}

// Base Button class
class BaseButton {
  constructor(buttonData, index) {
    this.data = buttonData;
    this.index = index;
    this.element = null;
    this.toggled = false;
    this.lockedUntil = 0; // ignore polled state while the user's change lands
  }

  createElement() {
    const el = document.createElement("div");
    el.classList.add("button_div");
    el.id = "button_" + this.index;

    this.element = el;

    this.applyBasicStyling();
    this.addContent();
    this.setupInteractions();

    return el;
  }

  /* ------------------------- */
  /*         CONTENT           */
  /* ------------------------- */

  applyBasicStyling() {
    // the deck style decides how the tile color is painted
    if (this.data.background_color) {
      this.element.style.setProperty("--tile", this.data.background_color);
    }
    this.element.style.color = readableText(this.data.text_color, this.data.background_color);
  }

  addContent() {
    // a dark strip behind the label, for text over a picture
    this.element.classList.toggle("label-backdrop", Boolean(this.data.label_backdrop));
    if (this.data.image) this.addImage();
    if (this.data.btn_text) this.addText();
    if (this.data.toggleable) this.addToggleable();
  }

  addImage() {
    const img = document.createElement("img");
    Object.assign(img, {
      src: this.data.image,
      draggable: false,
      alt: "Button Image",
    });
    img.style.width = img.style.height = `${this.data.image_size}%`;
    this.element.appendChild(img);
  }

  addText() {
    const text = document.createElement("h3");
    text.innerText = this.data.btn_text;
    text.style.zIndex = 2;
    this.element.appendChild(text);
  }

  addToggleable() {
    // Initial state; liveState keeps it up to date where the server can.
    request_data(this.data.command, "get").then((data) => {
      if (data !== null) this.applyState(data);
    });
  }

  /* ------------------------- */
  /*           STATE           */
  /* ------------------------- */

  getStateCommand() {
    const command = this.data.command;
    const hasState = this.data.toggleable || command?.startsWith("!");
    return hasState ? command : null;
  }

  applyState(value) {
    if (Date.now() < this.lockedUntil) return;
    if (Boolean(value) !== this.toggled) this.setToggled(Boolean(value));
  }

  lockState(ms = 1500) {
    this.lockedUntil = Date.now() + ms;
  }

  setToggled(on) {
    this.toggled = on;
    this.element.classList.toggle("toggled", on);
    this.applyAppearance(on);
  }

  // Swap in the "on" look configured in the button's on_appearance.
  applyAppearance(on) {
    const appearance = this.data.on_appearance;
    if (!appearance) return;
    const custom = on ? appearance : {};

    this.element.classList.toggle("custom-on", on);
    if (custom.background_color) {
      this.element.style.setProperty("--custom-state", custom.background_color);
    } else {
      this.element.style.removeProperty("--custom-state");
    }
    this.element.style.color = readableText(
      custom.text_color || this.data.text_color,
      custom.background_color || this.data.background_color);
    this._swapChild("img", custom.image, this.data.image, () => this.addImage(), "src");
    this._swapChild("h3", custom.text, this.data.btn_text, () => this.addText(), "innerText");
  }

  // Show `onValue` in the button's image or label, creating it if the button
  // has none while off.
  _swapChild(tag, onValue, offValue, create, property) {
    let child = this.element.querySelector(`:scope > ${tag}`);
    if (!child && onValue) {
      create();
      child = this.element.querySelector(`:scope > ${tag}:last-of-type`);
      child.dataset.onOnly = "true";
    }
    if (!child) return;
    if (!onValue && child.dataset.onOnly) child.remove();
    else child[property] = onValue || offValue;
  }

  /* ------------------------- */
  /*       INTERACTIONS        */
  /* ------------------------- */

  setupInteractions() {
    this.setupCommandExecution();
    this.setupClickEvents();
  }

  setupCommandExecution() {
    if (!this.hasPressAction()) return;

    const run = () => {
      if (!window.menu_open) this.press();
    };

    if (this.data.hold_to_confirm) attachHoldToConfirm(this.element, run);
    else this.element.addEventListener("click", run);
  }

  hasPressAction() {
    const command = this.data.command;
    return Boolean(command && (command.startsWith("$") || command.startsWith("/")));
  }

  async press() {
    const command = this.data.command;

    if (command.startsWith("$")) {
      deckNav.notePress(this.data);
      eval(command.slice(1));
      return;
    }

    const wasToggled = this.toggled;
    if (this.data.toggleable) {
      this.lockState();
      this.setToggled(!wasToggled);
    }
    await this.runTrigger(command, () => {
      if (this.data.toggleable) this.setToggled(wasToggled);
    });
  }

  async runTrigger(command, onFailure) {
    const view = deckNav.view;
    if (await send_command(command)) {
      deckNav.autoExit(view);
    } else {
      onFailure?.();
      this.flashError();
    }
  }

  flashError() {
    this.element.classList.add("failed");
    setTimeout(() => this.element.classList.remove("failed"), 800);
  }

  /* ------------------------- */
  /* CLICK / DBLCLICK / HOLD   */
  /* ------------------------- */

  setupClickEvents() {
    const dd = this.data;
    if (!(dd.single_click || dd.double_click || dd.hold)) return;

    const state = {
      isHolding: false,
      lastClickTime: 0,
      clickTimeout: null,
      holdTimeout: null,
      doubleClickThreshold: 300,
      holdThreshold: 600,
    };

    const start = (e) => {
      if (window.menu_open) return;
      e.preventDefault();

      clearTimeout(state.holdTimeout);
      state.holdTimeout = setTimeout(() => {
        state.isHolding = true;
        if (dd.hold) this.runTrigger(dd.hold);
      }, state.holdThreshold);
    };

    const end = (e) => {
      if (window.menu_open) return;
      e.preventDefault();
      clearTimeout(state.holdTimeout);

      if (state.isHolding) {
        state.isHolding = false;
        state.lastClickTime = 0;
        return;
      }

      const now = Date.now();
      const diff = now - state.lastClickTime;

      // DOUBLE CLICK
      if (diff < state.doubleClickThreshold) {
        clearTimeout(state.clickTimeout);
        if (dd.double_click) this.runTrigger(dd.double_click);
        state.lastClickTime = 0;
        return;
      }

      // SINGLE CLICK (si no hay doble click después)
      state.lastClickTime = now;
      if (dd.single_click) {
        state.clickTimeout = setTimeout(() => {
          this.runTrigger(dd.single_click);
        }, state.doubleClickThreshold);
      }
    };

    this.element.addEventListener("mousedown", start);
    this.element.addEventListener("mouseup", end);

    this.element.addEventListener("touchstart", start);
    this.element.addEventListener("touchend", end);
  }
}

// Monitor Button class
class MonitorButton extends BaseButton {
  constructor(buttonData, index) {
    super(buttonData, index);
    this.history = [];
    this.maxHistory = 60; // keep last 60 readings
    this.canvas = null;
    this.ctx = null;
    this.isNumeric = false;
  }

  setupInteractions() {
    super.setupInteractions();

    if (this.data.command !== "#monitor") return;

    Initialize_monitors(this.data.track ?? undefined);

    // Label (sits on top of canvas)
    const monitor = document.createElement("h2");
    monitor.style.cssText = "z-index:2; position:relative; pointer-events:none; margin:0;";
    monitor.setAttribute("data_from", this.data.collect_data_from);
    this.monitorLabel = monitor;

    // Canvas for sparkline (fills the button as background)
    const canvas = document.createElement("canvas");
    canvas.style.cssText = `
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      z-index: 1;
      border-radius: inherit;
      opacity: 0.6;
    `;
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");

    this.element.classList.add("is-control");
    this.element.appendChild(canvas);
    this.element.appendChild(monitor);

    // Watch for data updates via MutationObserver on the h2
    const observer = new MutationObserver(() => {
      const raw = monitor.innerText?.trim();
      this.onDataUpdate(raw);
    });
    observer.observe(monitor, { childList: true, subtree: true, characterData: true });

    // Also resize canvas when button resizes
    const ro = new ResizeObserver(() => this.resizeCanvas());
    ro.observe(this.element);
  }

  onDataUpdate(raw) {
    const num = parseFloat(raw);
    if (!isNaN(num)) {
      this.isNumeric = true;
      this.history.push(num);
      if (this.history.length > this.maxHistory) this.history.shift();
      this.drawSparkline();
    } else {
      this.isNumeric = false;
    }
  }

  resizeCanvas() {
    if (!this.canvas) return;
    const rect = this.element.getBoundingClientRect();
    this.canvas.width = rect.width;
    this.canvas.height = rect.height;
    this.drawSparkline();
  }

  drawSparkline() {
    if (!this.ctx || this.history.length < 2) return;

    const { width, height } = this.canvas;
    const ctx = this.ctx;
    const data = this.history;

    ctx.clearRect(0, 0, width, height);

    const min = Math.min(...data);
    const max = Math.max(...data);
    const range = max - min || 1;

    const pad = { top: 8, bottom: 8, left: 4, right: 4 };
    const drawW = width - pad.left - pad.right;
    const drawH = height - pad.top - pad.bottom;

    const toX = (i) => pad.left + (i / (data.length - 1)) * drawW;
    const toY = (v) => pad.top + (1 - (v - min) / range) * drawH;

    // Filled area under the line
    const gradient = ctx.createLinearGradient(0, pad.top, 0, height);

    // Use button's text color or fallback to a teal/blue
    const baseColor = readableText(this.data.text_color, this.data.background_color) || "#4dd0e1";
    gradient.addColorStop(0, baseColor + "88");
    gradient.addColorStop(1, baseColor + "11");

    ctx.beginPath();
    ctx.moveTo(toX(0), toY(data[0]));
    for (let i = 1; i < data.length; i++) {
      // Smooth curve via bezier
      const x0 = toX(i - 1), y0 = toY(data[i - 1]);
      const x1 = toX(i), y1 = toY(data[i]);
      const cpx = (x0 + x1) / 2;
      ctx.bezierCurveTo(cpx, y0, cpx, y1, x1, y1);
    }
    ctx.lineTo(toX(data.length - 1), height);
    ctx.lineTo(toX(0), height);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    // Line on top
    ctx.beginPath();
    ctx.moveTo(toX(0), toY(data[0]));
    for (let i = 1; i < data.length; i++) {
      const x0 = toX(i - 1), y0 = toY(data[i - 1]);
      const x1 = toX(i), y1 = toY(data[i]);
      const cpx = (x0 + x1) / 2;
      ctx.bezierCurveTo(cpx, y0, cpx, y1, x1, y1);
    }
    ctx.strokeStyle = baseColor;
    ctx.lineWidth = 2;
    ctx.stroke();

    // Dot at latest value
    const lastX = toX(data.length - 1);
    const lastY = toY(data[data.length - 1]);
    ctx.beginPath();
    ctx.arc(lastX, lastY, 3.5, 0, Math.PI * 2);
    ctx.fillStyle = baseColor;
    ctx.fill();

    // Optional: min/max faint horizontal lines
    if (range > 0) {
      ctx.strokeStyle = baseColor + "33";
      ctx.lineWidth = 0.5;
      ctx.setLineDash([4, 4]);
      ctx.beginPath();
      ctx.moveTo(pad.left, toY(max));
      ctx.lineTo(width - pad.right, toY(max));
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(pad.left, toY(min));
      ctx.lineTo(width - pad.right, toY(min));
      ctx.stroke();
      ctx.setLineDash([]);
    }
  }
}

// Volume each knob had before it was tapped to mute, by command.
const volumesBeforeMute = new Map();

// Slider Button class
class SliderButton extends BaseButton {
  setupInteractions() {
    super.setupInteractions();

    if (this.data.command && this.data.command.startsWith("!")) {
      this.createSlider();
    }
  }

  createSlider() {
    const range = document.createElement("input");

    this.element.classList.add("is-control");
    this.range = range;
    this.element.addEventListener("pointerdown", () => {
      this.dragging = true;
      const release = () => {
        window.removeEventListener("pointerup", release);
        window.removeEventListener("pointercancel", release);
        this.dragging = false;
        this.lockState();
      };
      window.addEventListener("pointerup", release);
      window.addEventListener("pointercancel", release);
    });

    request_data(this.data.command, "get").then((data) => {
      if (data !== null) this.applyState(data);
    });

    Object.assign(range, {
      type: "range",
      min: this.data.min,
      max: this.data.max
    });

    const rowSpan = (this.data.endrow || this.data.row) - this.data.row;
    const colSpan = (this.data.endcolumn || this.data.column) - this.data.column;
    const isSquare = rowSpan === colSpan;

    if (isSquare) {
      this.createKnob(range);
    } else {
      range.style.display = "none";
      this.element.appendChild(range);
      this.createTrack(range);
    }
  }

  applyState(value) {
    const number = Number(value);
    if (this.dragging || Date.now() < this.lockedUntil || !this.range || Number.isNaN(number)) return;

    this.range.value = number;
    if (this.knob) {
      this.showMuted(number === 0);
      this.updateKnobRotation(this.knob, number);
    }
    if (this.sliderTrack) this.updateSliderFill(number);
  }

  showMuted(muted) {
    this.element.classList.toggle("muted", muted);
  }

  createKnob(range) {
    range.style.display = "none";
    this.element.appendChild(range);

    const knobOuter = document.createElement("div");
    knobOuter.classList.add("knob-outer");
    this.knobOuter = knobOuter;

    const knob = document.createElement("div");
    this.knob = knob;
    knob.classList.add("knob");

    if (this.data.image) {
      // Hide the base tile's own avatar <img> (rendered directly on
      // this.element by BaseButton) so it doesn't show behind the knob.
      const baseImg = this.element.querySelector(":scope > img");
      if (baseImg) baseImg.style.display = "none";

      const avatar = document.createElement("img");
      avatar.src = this.data.image;
      avatar.classList.add("knob-avatar");
      avatar.draggable = false;
      knob.appendChild(avatar);
      knob.classList.add("knob--has-image");
      this.element.classList.add("knob-over-image");
    }

    const knobInner = document.createElement("div");
    knobInner.classList.add("knob-inner");

    const knobDot = document.createElement("div");
    knobDot.classList.add("knob-dot");

    knobInner.appendChild(knobDot);
    knob.appendChild(knobInner);
    knobOuter.appendChild(knob);

    const knobLabel = document.createElement("div");
    knobLabel.classList.add("knob-label");
    knobLabel.textContent = range.value || range.min || 0;
    this.knobLabel = knobLabel;

    knobOuter.appendChild(knobLabel);
    this.element.appendChild(knobOuter);

    // paint the ring immediately, don't wait for the async fetch
    this.updateKnobRotation(knob, range.value || this.data.min || 0);

    this.setupKnobEvents(knob, range);
  }

  updateKnobRotation(knob, value) {
    const min = parseFloat(this.data.min) || 0;
    const max = parseFloat(this.data.max) || 100;
    const pct = Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100));
    const angle = (pct / 100) * 270 - 135;

    knob.querySelector(".knob-inner").style.transform = `rotate(${angle}deg)`;

    const outer = knob.parentElement; // .knob-outer
    if (outer) {
      outer.style.setProperty("--pct", pct);
    }

    if (this.knobLabel) {
      this.knobLabel.textContent = Math.round(value);
    }
  }

  setupKnobEvents(knob, range) {
    let startY, startX, startValue, didDrag;
    const DRAG_THRESHOLD = 5;

    const toggleMute = () => {
      const command = this.data.command;
      const current = parseFloat(range.value) || 0;
      let target = 0;
      if (current > 0) {
        volumesBeforeMute.set(command, current);
      } else {
        target = volumesBeforeMute.get(command) ?? parseFloat(this.data.max) / 2;
        volumesBeforeMute.delete(command);
      }
      range.value = target;
      this.showMuted(target === 0);
      this.updateKnobRotation(knob, target);
      request_data(command + " " + target);
    };

    const onMove = (clientX, clientY) => {
      if (!didDrag) return;
      const deltaY = startY - clientY;
      const deltaX = clientX - startX;
      const delta = deltaY + deltaX;

      const min = parseFloat(this.data.min) || 0;
      const max = parseFloat(this.data.max) || 100;
      const sensitivity = (max - min) / 200;

      const newValue = Math.min(max, Math.max(min, startValue + delta * sensitivity));
      range.value = newValue;
      this.showMuted(newValue === 0);
      this.updateKnobRotation(knob, newValue);
    };

    // Mouse
    knob.addEventListener("mousedown", (e) => {
      didDrag = false;
      startY = e.clientY;
      startX = e.clientX;
      startValue = parseFloat(range.value) || 0;
      knob.classList.add("knob--dragging");

      const onMouseMove = (e) => {
        const dx = Math.abs(e.clientX - startX);
        const dy = Math.abs(e.clientY - startY);
        if (dx > DRAG_THRESHOLD || dy > DRAG_THRESHOLD) didDrag = true;
        onMove(e.clientX, e.clientY);
      };
      const onMouseUp = () => {
        if (!didDrag) toggleMute();
        else request_data(this.data.command + " " + range.value);
        knob.classList.remove("knob--dragging");
        window.removeEventListener("mousemove", onMouseMove);
        window.removeEventListener("mouseup", onMouseUp);
      };

      window.addEventListener("mousemove", onMouseMove);
      window.addEventListener("mouseup", onMouseUp);
      e.preventDefault();
    });

    // Touch
    knob.addEventListener("touchstart", (e) => {
      didDrag = false;
      const touch = e.touches[0];
      startY = touch.clientY;
      startX = touch.clientX;
      startValue = parseFloat(range.value) || 0;

      const onTouchMove = (e) => {
        const t = e.touches[0];
        const dx = Math.abs(t.clientX - startX);
        const dy = Math.abs(t.clientY - startY);
        if (dx > DRAG_THRESHOLD || dy > DRAG_THRESHOLD) didDrag = true;
        onMove(t.clientX, t.clientY);
      };
      const onTouchEnd = () => {
        if (!didDrag) toggleMute();
        else request_data(this.data.command + " " + range.value);
        knob.removeEventListener("touchmove", onTouchMove);
        knob.removeEventListener("touchend", onTouchEnd);
      };

      knob.addEventListener("touchmove", onTouchMove, { passive: true });
      knob.addEventListener("touchend", onTouchEnd);
      e.preventDefault();
    }, { passive: false });
  }

  createTrack(range) {
    const rowSpan = (this.data.endrow || this.data.row) - this.data.row;
    const colSpan = (this.data.endcolumn || this.data.column) - this.data.column;
    const isVertical = (rowSpan > colSpan) !== gridManager.flipped;

    const track = document.createElement("div");
    track.classList.add("slider-track", isVertical ? "vertical" : "horizontal");
    this.sliderTrack = track;
    this.sliderIsVertical = isVertical;

    const fill = document.createElement("div");
    fill.classList.add("slider-fill");

    const thumb = document.createElement("div");
    thumb.classList.add("slider-thumb");

    const bubble = document.createElement("div");
    bubble.classList.add("slider-bubble");
    this.sliderBubble = bubble;

    track.appendChild(fill);
    track.appendChild(thumb);
    track.appendChild(bubble);
    this.element.appendChild(track);

    this.updateSliderFill(range.value || this.data.min || 0);
    this.setupTrackEvents(track, range, isVertical);
  }

  updateSliderFill(value) {
    const min = parseFloat(this.data.min) || 0;
    const max = parseFloat(this.data.max) || 100;
    const pct = Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100));

    this.sliderTrack.style.setProperty("--pct", pct);
    this.element.classList.toggle("muted", Math.round(value) === 0);

    if (this.sliderBubble) {
      this.sliderBubble.textContent = Math.round(value);
    }
  }

  setupTrackEvents(track, range, isVertical) {
    const min = parseFloat(this.data.min) || 0;
    const max = parseFloat(this.data.max) || 100;

    const valueFromEvent = (e) => {
      const rect = track.getBoundingClientRect();
      let pct = isVertical
        ? 1 - (e.clientY - rect.top) / rect.height
        : (e.clientX - rect.left) / rect.width;
      pct = Math.min(1, Math.max(0, pct));
      return min + pct * (max - min);
    };

    const onPointerDown = (e) => {
      track.setPointerCapture(e.pointerId);
      track.classList.add("slider-track--dragging");
      const value = valueFromEvent(e);
      range.value = value;
      this.updateSliderFill(value);
      e.preventDefault();
    };

    const onPointerMove = (e) => {
      if (!track.hasPointerCapture(e.pointerId)) return;
      const value = valueFromEvent(e);
      range.value = value;
      this.updateSliderFill(value);
    };

    const onPointerUp = (e) => {
      if (!track.hasPointerCapture(e.pointerId)) return;
      track.releasePointerCapture(e.pointerId);
      track.classList.remove("slider-track--dragging");
      request_data(this.data.command + " " + range.value);
    };

    track.addEventListener("pointerdown", onPointerDown);
    track.addEventListener("pointermove", onPointerMove);
    track.addEventListener("pointerup", onPointerUp);
    track.addEventListener("pointercancel", onPointerUp);
  }
}

// Custom Generator Button class
class CustomButton extends BaseButton {
  createElement() {
    // Execute custom generator code
    eval(this.data.custom_generator);
    return null; // Custom generators handle their own DOM creation
  }
}



class ScrollPadButton extends BaseButton {
  setupInteractions() { } // Disables BaseButton

  createElement() {
    const pad = document.createElement("div");
    pad.classList.add("scrollpad", "button_div", "is-control");
    pad.id = "button_" + this.index;
    pad.tabIndex = 0;

    if (this.data.background_color) {
      pad.style.setProperty("--tile", this.data.background_color);
    }
    pad.style.color = readableText(this.data.text_color, this.data.background_color);

    const label = document.createElement("div");
    label.innerText = this.data.btn_text || "SCROLL PAD";
    pad.appendChild(label);

    ScrollPadButton.ensureSocketIO();

    const state = {
      dragging: false,
      lastPos: null,
      mode: this.data.scrollpad_mode || "relative",
      sensitivity: Number(this.data.sensitivity || 1),
      id: this.data.id || "scrollpad_" + Math.random().toString(36).slice(2, 9),
      collect_from: this.data.collect_data_from ?? null,
      rect: null,
      // Two-finger scroll state
      wheelMode: false,
      // Tracks each finger's last Y independently to get stable per-finger delta
      fingerLastY: new Map(),
      // Hold-for-right-click state
      holdTimer: null,
      holdFired: false,
      hasMoved: false,
      // Double-tap-and-drag (click & drag / selection)
      lastTapTime: 0,       // timestamp of last clean tap release
      dragLockTimer: null,  // waits to confirm the finger stayed down
      dragLocked: false,    // true while mouse button is held for drag
    };

    // All active pointer positions (used only to detect finger count)
    const activeTouches = new Map();

    const sendMove = payload =>
      ScrollPadButton.socketIOSend({
        type: "scrollpad_move",
        id: state.id,
        collect_from: state.collect_from,
        payload
      });

    // ─────────────────────────────────────────────
    // HOLD TIMER  (right-click after 2 s, no movement)
    // ─────────────────────────────────────────────
    const startHoldTimer = () => {
      clearHoldTimer();
      state.holdFired = false;
      state.hasMoved = false;
      state.holdTimer = setTimeout(() => {
        if (!state.hasMoved && activeTouches.size === 1) {
          state.holdFired = true;
          sendMove({ mode: "hold", ts: Date.now() });
          // Visual feedback: brief flash
          pad.classList.add("pad-hold");
          setTimeout(() => pad.classList.remove("pad-hold"), 200);
        }
      }, 2000);
    };

    const clearHoldTimer = () => {
      if (state.holdTimer !== null) {
        clearTimeout(state.holdTimer);
        state.holdTimer = null;
      }
    };

    // ─────────────────────────────────────────────
    // DRAG-LOCK HELPERS  (double-tap + hold → click & drag)
    // ─────────────────────────────────────────────
    const DOUBLE_TAP_MS = 300; // max ms between tap and second touch
    const DRAG_LOCK_MS = 150; // finger must stay down this long after double-tap

    const enterDragLock = () => {
      state.dragLocked = true;
      state.dragLockTimer = null;
      sendMove({ mode: "drag_start", ts: Date.now() });
      // Visual feedback: blue tint while dragging
      pad.classList.add("pad-drag");
    };

    const exitDragLock = () => {
      if (!state.dragLocked) return;
      state.dragLocked = false;
      sendMove({ mode: "drag_end", ts: Date.now() });
      pad.classList.remove("pad-drag");
    };

    const clearDragLockTimer = () => {
      if (state.dragLockTimer !== null) {
        clearTimeout(state.dragLockTimer);
        state.dragLockTimer = null;
      }
    };

    // ─────────────────────────────────────────────
    // MOUSE MOVEMENT  (single finger / pointer)
    // ─────────────────────────────────────────────
    const handleMove = (x, y) => {
      if (state.wheelMode) return;

      if (!state.lastPos) {
        state.lastPos = { x, y };
        return;
      }

      const { lastPos, rect, sensitivity, mode } = state;

      if (mode === "relative") {
        sendMove({
          mode,
          dx: Math.round((x - lastPos.x) * sensitivity),
          dy: Math.round((y - lastPos.y) * sensitivity),
          ts: Date.now()
        });
      } else {
        sendMove({
          mode,
          x: Math.min(1, Math.max(0, (x - rect.left) / rect.width)),
          y: Math.min(1, Math.max(0, (y - rect.top) / rect.height)),
          ts: Date.now()
        });
      }

      state.lastPos = { x, y };
    };

    // ─────────────────────────────────────────────
    // TWO-FINGER SCROLL
    //
    // FIX: instead of comparing finger positions to each other
    // (unstable — Map order can vary), we track each finger's own
    // previous Y and accumulate the average delta across both fingers.
    // This means the sign is always correct and there's no flip.
    // ─────────────────────────────────────────────
    const processTwoFingerScroll = (pointerId, currentY) => {
      if (activeTouches.size !== 2) return;

      const prevY = state.fingerLastY.get(pointerId);
      state.fingerLastY.set(pointerId, currentY);

      if (prevY === undefined) return; // first sample for this finger

      const dy = currentY - prevY; // positive = finger moved down = scroll up (natural)

      if (Math.abs(dy) > 1) {
        sendMove({
          mode: "wheel",
          // Negate so "fingers move down → content scrolls down" (matches natural scroll)
          dy: -(dy * 0.5 * state.sensitivity),
          ts: Date.now()
        });
      }
    };

    // ─────────────────────────────────────────────
    // END INTERACTION
    // ─────────────────────────────────────────────
    const endInteraction = () => {
      clearHoldTimer();
      clearDragLockTimer();

      if (state.dragLocked) {
        // Finger lifted while drag-locked → release mouse button
        exitDragLock();
        state.dragging = false;
        state.lastPos = null;
        state.wheelMode = false;
        state.fingerLastY.clear();
        setTimeout(() => (window.isUsingScrollPad = false), 250);
        return;
      }

      if (!state.dragging) return;

      state.dragging = false;
      state.lastPos = null;
      state.wheelMode = false;
      state.fingerLastY.clear();

      if (!state.holdFired) {
        sendMove({ mode: "stop", ts: Date.now() });
      }

      setTimeout(() => (window.isUsingScrollPad = false), 250);
    };

    // ─────────────────────────────────────────────
    // POINTER EVENTS
    // ─────────────────────────────────────────────
    pad.addEventListener("pointerdown", ev => {
      if (window.menu_open) return;
      ev.preventDefault();

      window.isUsingScrollPad = true;

      activeTouches.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
      state.fingerLastY.set(ev.pointerId, ev.clientY);

      pad.setPointerCapture(ev.pointerId);

      if (activeTouches.size === 1) {
        state.dragging = true;
        state.wheelMode = false;
        state.rect = pad.getBoundingClientRect();
        state.lastPos = { x: ev.clientX, y: ev.clientY };

        const now = Date.now();
        const timeSinceLastTap = now - state.lastTapTime;

        if (timeSinceLastTap < DOUBLE_TAP_MS && !state.dragLocked) {
          // Second tap arrived quickly — wait DRAG_LOCK_MS to see if finger stays down
          clearDragLockTimer();
          state.dragLockTimer = setTimeout(() => {
            // Finger is still down → enter drag lock (mouse button held)
            enterDragLock();
            // Don't start hold-for-right-click during a drag
            clearHoldTimer();
          }, DRAG_LOCK_MS);
          // Don't start hold timer yet — we're in double-tap detection window
        } else {
          // Normal first tap
          startHoldTimer();
        }
      }

      if (activeTouches.size === 2) {
        state.wheelMode = true;
        state.hasMoved = true;
        clearHoldTimer();
        clearDragLockTimer();
      }
    });

    pad.addEventListener("pointermove", ev => {
      if (window.menu_open) return;
      ev.preventDefault();

      if (!activeTouches.has(ev.pointerId)) return;

      activeTouches.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });

      if (state.wheelMode) {
        processTwoFingerScroll(ev.pointerId, ev.clientY);
        return;
      }

      // Snapshot BEFORE handleMove mutates state.lastPos
      const prevPos = state.lastPos;

      // Single-finger move
      handleMove(ev.clientX, ev.clientY);

      // If moved significantly, cancel the hold timer
      if (!state.hasMoved && prevPos) {
        const dx = ev.clientX - prevPos.x;
        const dy = ev.clientY - prevPos.y;
        if (Math.sqrt(dx * dx + dy * dy) > 8) {
          state.hasMoved = true;
          clearHoldTimer();
        }
      }
    });

    pad.addEventListener("pointerup", ev => {
      ev.preventDefault();
      activeTouches.delete(ev.pointerId);
      state.fingerLastY.delete(ev.pointerId);

      if (activeTouches.size < 2) {
        state.wheelMode = false;
      }

      if (activeTouches.size === 0) {
        // If the drag-lock timer is still pending, this was a quick lift —
        // treat as a normal tap (record time) and cancel the drag-lock attempt
        if (state.dragLockTimer !== null) {
          clearDragLockTimer();
          // Record this as a valid tap time so a future quick tap can trigger drag-lock
          if (!state.hasMoved) state.lastTapTime = Date.now();
        } else if (!state.dragLocked && !state.hasMoved && !state.holdFired) {
          // Clean tap — record time for double-tap detection
          state.lastTapTime = Date.now();
        }

        endInteraction();
      }

      try { pad.releasePointerCapture(ev.pointerId); } catch { }
    });

    pad.addEventListener("pointercancel", ev => {
      activeTouches.delete(ev.pointerId);
      state.fingerLastY.delete(ev.pointerId);
      endInteraction();
    });

    pad.addEventListener("pointerleave", ev => {
      activeTouches.delete(ev.pointerId);
      state.fingerLastY.delete(ev.pointerId);
      endInteraction();
    });

    // PC mouse wheel
    pad.addEventListener("wheel", ev => {
      if (window.menu_open) return;
      ev.preventDefault();
      sendMove({
        mode: "wheel",
        dy: Math.round(ev.deltaY * state.sensitivity),
        ts: Date.now()
      });
    }, { passive: false });

    this.element = pad;
    return pad;
  }

  // ── SOCKET.IO ──────────────────────────────────
  static socket = null;

  static ensureSocketIO() {
    if (typeof io === "undefined")
      return console.error("[ScrollPad] Socket.IO not loaded");

    if (!ScrollPadButton.socket) {
      ScrollPadButton.socket = io();
      ScrollPadButton.socket.on("connect", () =>
        console.log("[ScrollPad] Connected")
      );
      ScrollPadButton.socket.on("disconnect", () =>
        console.log("[ScrollPad] Disconnected")
      );
    }
  }

  static socketIOSend(data) {
    if (!ScrollPadButton.socket?.connected)
      return console.warn("[ScrollPad] Not connected:", data);

    ScrollPadButton.socket.emit("scrollpad_move", data);
  }
}



// Which multi-action buttons are on their second sequence, kept across renders.
const alternateStates = new Map();

class MultiActionButton extends BaseButton {
  stateKey() {
    return `${window.folder_name}:${this.data.row}:${this.data.column}`;
  }

  addContent() {
    super.addContent();
    if (this.data.alt_actions?.length && alternateStates.get(this.stateKey())) {
      this.setToggled(true);
    }
  }

  getStateCommand() {
    return null;
  }

  hasPressAction() {
    return Array.isArray(this.data.actions) && this.data.actions.length > 0;
  }

  async press() {
    if (this.running) return;
    this.running = true;
    this.element.classList.add("running");

    const view = deckNav.view;
    const key = this.stateKey();
    const alternates = Boolean(this.data.alt_actions?.length);
    const second = alternates && this.toggled;

    try {
      const { ok, navigated } = await this.runSteps(second ? this.data.alt_actions : this.data.actions);
      if (!ok) return this.flashError();
      if (alternates) {
        alternateStates.set(key, !second);
        this.setToggled(!second);
      }
      if (!navigated) deckNav.autoExit(view);
    } finally {
      this.running = false;
      this.element.classList.remove("running");
    }
  }

  // Runs the steps one after another and stops at the first failure.
  async runSteps(steps) {
    let navigated = false;

    for (const step of steps) {
      if (step.delay_ms !== undefined) {
        await new Promise(resolve => setTimeout(resolve, step.delay_ms));
        continue;
      }
      const command = step.command;
      if (!command) continue;

      if (command.startsWith("$")) {
        navigated = true;
        try {
          deckNav.notePress(this.data);
          await eval(command.slice(1));
        } catch (e) {
          console.error("MultiAction eval error:", e);
          return { ok: false, navigated };
        }
      } else if (command.startsWith("/") || command.startsWith("!")) {
        if (!await send_command(command)) return { ok: false, navigated };
      }
    }
    return { ok: true, navigated };
  }
}



const gridManager = new GridManager();

