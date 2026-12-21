import sys,tkinter as tk
from tkinter import ttk
from pathlib import Path
from gui_login import LoginDialog
def main():
    root=tk.Tk();root.withdraw()
    style=ttk.Style(root);style.theme_use('clam')
    style.configure('Accent.TButton',background='#427bf2',foreground='#ffffff')
    ok=[False]
    def success():
        ok[0]=True;root.quit()
    win=LoginDialog(root,Path(sys.argv[1]),success)
    win.transient('');win.deiconify();win.lift()
    win.bind('<Destroy>',lambda e:root.quit() if e.widget is win else None)
    root.mainloop()
    try:root.destroy()
    except tk.TclError:pass
    return 0 if ok[0] else 1
if __name__=='__main__':sys.exit(main())
