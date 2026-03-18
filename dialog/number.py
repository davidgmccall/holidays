from tkinter import HORIZONTAL, IntVar, Label, Scale

from dialog.display import Dialog


class NumberDialog(Dialog):
    def __init__(
        self, parent, value, title=None, label="Duration/\nSpeed:", from_=None, to=None
    ):
        self.valueVar = IntVar()
        self.valueVar.set(value)
        self.value = value
        self.label = label
        self.from_ = from_
        if self.from_ is None:
            self.from_ = 1
        self.to = to
        if self.to is None:
            self.to = 2000
        Dialog.__init__(self, parent, title)

    def body(self, master):
        Label(master, text=self.label).grid(row=0)
        self.scale = Scale(
            master,
            variable=self.valueVar,
            from_=self.from_,
            to=self.to,
            length=self.parent.winfo_width() * 2 // 3,
            orient=HORIZONTAL,
        )
        self.scale.grid(row=0, column=1)
        return self.scale

    def apply(self):
        self.value = self.scale.get()
