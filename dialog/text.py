from tkinter import END, Entry, Label

from dialog.display import Dialog


class TextDialog(Dialog):
    def body(self, master):
        Label(master, text="Text:").grid(row=0)
        self.entry = Entry(master)
        self.entry.grid(row=0, column=1)
        if self.text is not None:
            self.entry.delete(0, END)
            self.entry.insert(0, self.text)
        return self.entry

    def apply(self):
        self.text = self.entry.get()
