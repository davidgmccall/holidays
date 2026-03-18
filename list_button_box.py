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
    Scrollbar,
    Y,
)

from print_exception import print_exception


class ListButtonBox(Frame):
    def __init__(self, parent, width=400, height=100):
        Frame.__init__(self, parent)
        self.parent = parent

        # self.xscrlbr = Scrollbar(self.parent, orient=HORIZONTAL)
        # self.xscrlbr.pack(fill=X, side=BOTTOM)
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
        #                   xscrollcommand=self.xscrlbr.set,
        self.canv.pack(fill=BOTH)
        # self.xscrlbr.config(command=self.canv.xview)
        self.yscrlbr.config(command=self.canv.yview)

        self.buttons = Frame(self.parent)
        self.buttons_id = self.canv.create_window(0, 0, window=self.buttons, anchor=NW)
        self.buttons.bind("<Configure>", self._configure_buttons)
        self.canv.bind("<Configure>", self._configure_buttons)
        # self.xscrlbr.lift(self.buttons)
        self.yscrlbr.lift(self.buttons)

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
                    if num_children > 0:
                        self.canv.yview_moveto(i / num_children)
                    child.config(relief=RIDGE, state=ACTIVE)
                else:
                    child.config(relief=RAISED, state=NORMAL)
                i += 1
        except:
            print_exception()
