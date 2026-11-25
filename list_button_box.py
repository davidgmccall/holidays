from tkinter import (
    ACTIVE,
    BOTH,
    NORMAL,
    NW,
    RAISED,
    RIDGE,
    RIGHT,
    VERTICAL,
    Canvas,
    Frame,
    Label,
    Toplevel,
    Scrollbar,
    Y,
)

from print_exception import print_exception


class ListButtonBox(Frame):
    def __init__(self, parent, width=400, height=100):
        Frame.__init__(self, parent)
        self.parent = parent

        self.yscrlbr = Scrollbar(self.parent, orient=VERTICAL)
        self.yscrlbr.pack(fill=Y, side=RIGHT)
        self.canv = Canvas(
            self.parent,
            height=height,
            width=width,
            bd=0,
            highlightthickness=2,
            yscrollcommand=self.yscrlbr.set,
        )
        self.canv.pack(fill=BOTH)
        self.yscrlbr.config(command=self.canv.yview)

        self.buttons = Frame(self.parent)
        self.canv.create_window(0, 0, window=self.buttons, anchor=NW)
        self.buttons.bind("<Configure>", self._configure_buttons)
        self.canv.bind("<Configure>", self._configure_buttons)
        self.yscrlbr.lift(self.buttons)
        for widget in (self.canv, self.buttons, self.yscrlbr):
            self._bind_mousewheel(widget)

    def _bind_mousewheel(self, widget):
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            widget.bind(sequence, self._on_mousewheel)

    def _on_mousewheel(self, event):
        """Scroll only this list, including when the pointer is over a row."""
        if event.num == 4:
            units = -1
        elif event.num == 5:
            units = 1
        elif event.delta:
            units = max(1, abs(event.delta) // 120)
            if event.delta > 0:
                units = -units
        else:
            return "break"
        self.canv.yview_scroll(units, "units")
        return "break"

    def _create_drag_preview(self, button):
        """Float a copy of the row, including its thumbnail, above the list."""
        preview = Toplevel(button)
        preview.withdraw()
        preview.overrideredirect(True)
        preview.attributes("-topmost", True)
        options = {name: button.cget(name) for name in (
            "text", "image", "compound", "anchor", "justify", "font",
            "foreground", "background", "padx", "pady",
        )}
        Label(preview, **options, relief=RAISED, borderwidth=2).pack(fill=BOTH, expand=True)
        return preview

    def bind_drag(self, button, index, reorder):
        """Keep normal clicks, but treat a vertical drag as a playlist move."""
        state = {"start": None, "dragging": False, "target": None, "relief": None, "preview": None, "offset": 0}

        def clear_target():
            target = state["target"]
            if target is not None and target.winfo_exists():
                target.config(relief=state["relief"])
            state["target"] = None

        def clear_preview():
            preview = state["preview"]
            if preview is not None:
                preview.destroy()
                state["preview"] = None

        def press(event):
            clear_preview()
            clear_target()
            state["offset"] = event.y
            state["start"] = event.y_root
            state["dragging"] = False
            return "break"

        def motion(event):
            if state["start"] is None:
                return
            if abs(event.y_root - state["start"]) >= 6:
                state["dragging"] = True
            if not state["dragging"]:
                return
            if state["preview"] is None:
                state["preview"] = self._create_drag_preview(button)
            preview = state["preview"]
            x = button.winfo_rootx() + 12
            y = event.y_root - state["offset"]
            preview.geometry(f"{button.winfo_width()}x{button.winfo_height()}{x:+d}{y:+d}")
            preview.deiconify()
            clear_target()
            top = self.canv.winfo_rooty()
            bottom = top + self.canv.winfo_height()
            if event.y_root < top + 15:
                self.canv.yview_scroll(-1, "units")
            elif event.y_root > bottom - 15:
                self.canv.yview_scroll(1, "units")
            if not top <= event.y_root < bottom:
                return
            for child in self.buttons.winfo_children():
                y = child.winfo_rooty()
                if y <= event.y_root < y + child.winfo_height():
                    state["target"] = child
                    state["relief"] = child.cget("relief")
                    child.config(relief="sunken")
                    break

        def release(event):
            if not state["dragging"]:
                state["start"] = None
                if (0 <= event.x < button.winfo_width() and
                        0 <= event.y < button.winfo_height()):
                    button.invoke()
                return "break"
            motion(event)
            children = self.buttons.winfo_children()
            target = state["target"]
            clear_target()
            clear_preview()
            state["start"] = None
            state["dragging"] = False
            # Suppress the normal button release command after a drag.
            if target in children and index < len(children) and children[index] is button:
                destination = children.index(target)
                if destination != index:
                    reorder(index, destination)
            return "break"

        def destroyed(_event):
            clear_preview()

        self._bind_mousewheel(button)
        button.bind("<Destroy>", destroyed, add="+")
        button.bind("<ButtonPress-1>", press)
        button.bind("<B1-Motion>", motion)
        button.bind("<ButtonRelease-1>", release)

    def _configure_buttons(self, _event=None):
        size = (self.buttons.winfo_reqwidth(), self.buttons.winfo_reqheight())
        self.canv.config(scrollregion="0 0 %s %s" % size)
        for child in self.buttons.winfo_children():
            child.config(width=self.canv.winfo_width() - int(self.yscrlbr["width"]) - 5)

    def scroll_to(self, index):
        try:
            i = 0
            children = self.buttons.winfo_children()
            num_children = float(len(children))
            for child in children:
                if i == index:
                    self.canv.yview_moveto(i / num_children)
                    child.config(relief=RIDGE, state=ACTIVE)
                else:
                    child.config(relief=RAISED, state=NORMAL)
                i += 1
        except Exception:
            print_exception()
