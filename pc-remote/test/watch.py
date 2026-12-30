"""A window that writes down every mouse and keyboard event that really arrives."""
import tkinter as tk, sys, json
r = tk.Tk(); r.geometry('800x600+0+0'); r.title('watch'); f = open(sys.argv[1], 'w', buffering=1, encoding='utf-8')
t = tk.Text(r, font=('Arial', 14)); t.pack(fill='both', expand=True); r.attributes('-topmost', True)
def w(k, **a): f.write(json.dumps(dict(k=k, **a)) + '\n')
for n in (1, 2, 3):
    r.bind_all('<ButtonPress-%d>' % n, lambda e, n=n: w('down', b=n, x=e.x_root, y=e.y_root), add='+'); r.bind_all('<ButtonRelease-%d>' % n, lambda e, n=n: w('up', b=n, x=e.x_root, y=e.y_root), add='+')
r.bind_all('<Double-Button-1>', lambda e: w('double'), add='+'); r.bind_all('<B1-Motion>', lambda e: w('drag', x=e.x_root, y=e.y_root), add='+')
r.bind_all('<MouseWheel>', lambda e: w('wheel', d=e.delta), add='+'); r.bind_all('<Button-4>', lambda e: w('wheel', d=120), add='+'); r.bind_all('<Button-5>', lambda e: w('wheel', d=-120), add='+')
r.bind_all('<KeyPress>', lambda e: w('key', s=e.keysym, st=e.state), add='+')
def say(): w('text', v=t.get('1.0', 'end-1c'), px=r.winfo_pointerx(), py=r.winfo_pointery()); r.after(200, say)
def go(): t.focus_force(); r.lift()
r.after(300, go); r.after(900, go); say(); r.mainloop()
