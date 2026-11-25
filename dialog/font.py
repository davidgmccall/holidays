"""Modal font chooser with isolated Pillow previews."""
import copy
import os
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageDraw, ImageFont, ImageTk
from element import UntilDisplayElement
from global_vars import Vars


def font_name(path):
    try:
        return ' '.join(ImageFont.truetype(path, 16).getname())
    except (OSError, ValueError):
        return os.path.splitext(os.path.basename(path))[0]


def render_preview(element, path):
    sample = copy.copy(element)
    sample.fontPath = path
    width, height = Vars.DISPLAY_X_WIDTH, Vars.DISPLAY_Y_HEIGHT
    if isinstance(sample, UntilDisplayElement):
        return sample._renderCountdownImage(width, height)
    image = Image.new('RGB', (width, height), sample.backgroundColor)
    if sample.wordsPerLine:
        for mask, x, y in sample._buildLetterLayout(width, height):
            image.paste(sample.foregroundColor, (x, y), mask)
    else:
        font = ImageFont.truetype(path, max(1, height + sample.adjHeightText))
        draw = ImageDraw.Draw(image)
        box = draw.textbbox((0, 0), sample.data, font=font, anchor='la')
        draw.fontmode = '0' if sample.antiAliasing else '1'
        draw.text((0, min(0, height - (box[3]-box[1])) + sample.adjYText),
                  sample.data, font=font, fill=sample.foregroundColor)
    return image


class FontDialog:
    def __init__(self, parent, element, paths):
        self.value = None
        self.window = win = tk.Toplevel(parent)
        win.title('Select Font')
        win.transient(parent)
        self.entries = sorted(((font_name(p), p) for p in dict.fromkeys(paths)), key=lambda x: x[0].casefold())
        self.selected = element.fontPath
        self.element = element
        self.search = tk.StringVar(master=win)
        ttk.Label(win, text='Search fonts:').grid(row=0, column=0, sticky='w', padx=8)
        entry = ttk.Entry(win, textvariable=self.search)
        entry.grid(row=1, column=0, sticky='ew', padx=8)
        frame = ttk.Frame(win)
        frame.grid(row=2, column=0, sticky='nsew', padx=8, pady=8)
        self.listbox = tk.Listbox(frame, width=36, height=18, exportselection=False)
        scroll = ttk.Scrollbar(frame, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        self.preview = ttk.Label(win)
        self.preview.grid(row=1, column=1, rowspan=2, padx=8, pady=8)
        self.status = ttk.Label(win, wraplength=400)
        self.status.grid(row=3, column=0, columnspan=2, sticky='w', padx=8)
        buttons = ttk.Frame(win)
        buttons.grid(row=4, column=0, columnspan=2, pady=8)
        self.ok = ttk.Button(buttons, text='OK', command=self.accept)
        self.ok.pack(side='left', padx=4)
        ttk.Button(buttons, text='Cancel', command=win.destroy).pack(side='left', padx=4)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(2, weight=1)
        self.listbox.bind('<<ListboxSelect>>', self.changed)
        self.search.trace_add('write', self.filter)
        win.bind('<Escape>', lambda event: win.destroy())
        self.filter()
        entry.focus_set()
        win.wait_visibility()
        win.grab_set()
        parent.wait_window(win)

    def filter(self, *_):
        term = self.search.get().casefold()
        self.visible = [(name, path) for name, path in self.entries if term in name.casefold()]
        self.listbox.delete(0, 'end')
        for name, path in self.visible:
            self.listbox.insert('end', name)
        if self.visible:
            index = next((i for i, (_, p) in enumerate(self.visible) if p == self.selected), 0)
            self.listbox.selection_set(index)
            self.listbox.see(index)
        self.changed()

    def changed(self, *_):
        indices = self.listbox.curselection()
        self.ok.configure(state='disabled')
        if not indices:
            self.preview.configure(image='')
            self.status.configure(text='No matching fonts')
            return
        name, self.selected = self.visible[indices[0]]
        try:
            image = render_preview(self.element, self.selected)
            image.thumbnail((280, 400), Image.Resampling.NEAREST)
            self.photo = ImageTk.PhotoImage(image, master=self.window)
            self.preview.configure(image=self.photo)
            self.status.configure(text=name)
            self.ok.configure(state='normal')
        except (OSError, ValueError) as exc:
            self.preview.configure(image='')
            self.status.configure(text=f'Cannot preview font: {exc}')

    def accept(self):
        if str(self.ok.cget('state')) != 'disabled':
            self.value = self.selected
            self.window.destroy()
