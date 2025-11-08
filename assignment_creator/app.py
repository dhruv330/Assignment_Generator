import logging
logging.basicConfig(level=logging.INFO)
import os
import random
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
try:
    import ttkbootstrap as tb
    from ttkbootstrap.constants import *
    HAVE_TTKB = True
except Exception:
    HAVE_TTKB = False
import pandas as pd
from pdf_utils import render_assignment_pdf, ensure_dir
from PIL import Image, ImageTk
APP_TITLE = 'Assignment Creator & Distributor'
DEFAULT_EXPORT_DIR = os.path.join(os.path.dirname(__file__), 'exports')
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
ASSETS_DIR = os.path.join(os.path.dirname(__file__), 'assets')

class App(tk.Tk if not HAVE_TTKB else tb.Window):

    def __init__(self):
        super().__init__(themename='flatly') if HAVE_TTKB else super().__init__()
        self.title(APP_TITLE)
        self.geometry('1100x720')
        self.students_df = pd.DataFrame(columns=['name', 'roll', 'class', 'section'])
        self.questions = []
        self.export_dir = DEFAULT_EXPORT_DIR
        self.logo_path = os.path.join(ASSETS_DIR, 'MU.png')
        self.assignment_title = tk.StringVar(value='Mid-Exam - Python Fundamentals')
        self.assignment_instructions = tk.StringVar(value='Answer all questions. Show work where applicable.')
        self.assignment_footer = tk.StringVar(value='— Good luck! —')
        self.topic_filter = tk.StringVar(value='')
        self.count_easy = tk.IntVar(value=2)
        self.count_medium = tk.IntVar(value=2)
        self.count_hard = tk.IntVar(value=1)
        self.rubric = []
        self._build_ui()
        self._load_defaults()

    def _build_ui(self):
        top = ttk.Frame(self, padding=10)
        top.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(top, text=APP_TITLE, font=('Segoe UI', 16, 'bold')).pack(side=tk.LEFT)
        ttk.Button(top, text='Set Export Folder', command=self.choose_export_dir).pack(side=tk.RIGHT, padx=5)
        self.export_lbl = ttk.Label(top, text=self.export_dir, foreground='#555')
        self.export_lbl.pack(side=tk.RIGHT, padx=5)
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.tab_students = ttk.Frame(notebook, padding=10)
        self.tab_questions = ttk.Frame(notebook, padding=10)
        self.tab_template = ttk.Frame(notebook, padding=10)
        self.tab_rubric = ttk.Frame(notebook, padding=10)
        self.tab_generate = ttk.Frame(notebook, padding=10)
        notebook.add(self.tab_students, text='Students')
        notebook.add(self.tab_questions, text='Questions')
        notebook.add(self.tab_template, text='Template')
        notebook.add(self.tab_rubric, text='Rubric')
        notebook.add(self.tab_generate, text='Preview & Generate')
        self._build_students_tab()
        self._build_questions_tab()
        self._build_template_tab()
        self._build_rubric_tab()
        self._build_generate_tab()

    def _build_students_tab(self):
        btns = ttk.Frame(self.tab_students)
        btns.pack(fill=tk.X, pady=6)
        ttk.Button(btns, text='Load Students CSV', command=self.load_students).pack(side=tk.LEFT)
        ttk.Button(btns, text='Save Table to CSV', command=self.save_students_csv).pack(side=tk.LEFT, padx=6)
        self.students_tree = ttk.Treeview(self.tab_students, columns=('name', 'roll', 'class', 'section'), show='headings', height=18)
        for col in ('name', 'roll', 'class', 'section'):
            self.students_tree.heading(col, text=col.capitalize())
            self.students_tree.column(col, width=180 if col == 'name' else 100)
        self.students_tree.pack(fill=tk.BOTH, expand=True)

    def load_students(self):
        path = filedialog.askopenfilename(title='Select Students CSV', filetypes=[('CSV Files', '*.csv')])
        if not path:
            return
        try:
            df = pd.read_csv(path)
            required = {'name', 'roll', 'class', 'section'}
            if not required.issubset(set(df.columns)):
                messagebox.showerror('Invalid CSV', f"CSV must have columns: {', '.join(sorted(required))}")
                return
            self.students_df = df
            self._refresh_students_table()
            messagebox.showinfo('Loaded', f'Loaded {len(df)} students.')
        except Exception as e:
            messagebox.showerror('Error', str(e))

    def save_students_csv(self):
        if self.students_df.empty:
            messagebox.showwarning('No data', 'Nothing to save.')
            return
        path = filedialog.asksaveasfilename(defaultextension='.csv', filetypes=[('CSV Files', '*.csv')])
        if path:
            try:
                self.students_df.to_csv(path, index=False)
                messagebox.showinfo('Saved', f'Saved to {path}')
            except Exception as e:
                messagebox.showerror('Error', str(e))

    def _refresh_students_table(self):
        for record in self.students_tree.get_children():
            self.students_tree.delete(record)
        for _, row in self.students_df.iterrows():
            self.students_tree.insert('', tk.END, values=(row['name'], row['roll'], row['class'], row['section']))

    def _build_questions_tab(self):
        top = ttk.Frame(self.tab_questions)
        top.pack(fill=tk.X)
        ttk.Button(top, text='Load Question Bank (JSON)', command=self.load_questions).pack(side=tk.LEFT)
        ttk.Button(top, text='Save Question Bank', command=self.save_questions).pack(side=tk.LEFT, padx=6)
        ttk.Label(top, text='Topic filter:').pack(side=tk.LEFT, padx=(20, 4))
        ttk.Entry(top, textvariable=self.topic_filter, width=20).pack(side=tk.LEFT)
        ttk.Label(top, text='Easy').pack(side=tk.LEFT, padx=(20, 4))
        spin_e = ttk.Spinbox(top, from_=0, to=20, textvariable=self.count_easy, width=5)
        spin_e.pack(side=tk.LEFT)
        ttk.Label(top, text='Medium').pack(side=tk.LEFT, padx=(10, 4))
        spin_m = ttk.Spinbox(top, from_=0, to=20, textvariable=self.count_medium, width=5)
        spin_m.pack(side=tk.LEFT)
        ttk.Label(top, text='Hard').pack(side=tk.LEFT, padx=(10, 4))
        spin_h = ttk.Spinbox(top, from_=0, to=20, textvariable=self.count_hard, width=5)
        spin_h.pack(side=tk.LEFT)
        cols = ('id', 'text', 'difficulty', 'topic')
        self.q_tree = ttk.Treeview(self.tab_questions, columns=cols, show='headings', height=18)
        for c in cols:
            self.q_tree.heading(c, text=c.capitalize())
            self.q_tree.column(c, width=120 if c != 'text' else 600)
        self.q_tree.pack(fill=tk.BOTH, expand=True, pady=8)
        edit = ttk.LabelFrame(self.tab_questions, text='Add / Edit Question')
        edit.pack(fill=tk.X, pady=6)
        self.q_id = tk.StringVar()
        self.q_text = tk.StringVar()
        self.q_diff = tk.StringVar(value='easy')
        self.q_topic = tk.StringVar(value='general')
        frm = ttk.Frame(edit)
        frm.pack(fill=tk.X, padx=8, pady=8)
        ttk.Label(frm, text='ID').grid(row=0, column=0, sticky='w')
        ttk.Entry(frm, textvariable=self.q_id, width=8).grid(row=0, column=1, padx=6)
        ttk.Label(frm, text='Difficulty').grid(row=0, column=2, sticky='w')
        ttk.Combobox(frm, values=['easy', 'medium', 'hard'], textvariable=self.q_diff, width=12).grid(row=0, column=3, padx=6)
        ttk.Label(frm, text='Topic').grid(row=0, column=4, sticky='w')
        ttk.Entry(frm, textvariable=self.q_topic, width=20).grid(row=0, column=5, padx=6)
        ttk.Label(frm, text='Text').grid(row=1, column=0, sticky='w', pady=(8, 0))
        ttk.Entry(frm, textvariable=self.q_text, width=100).grid(row=1, column=1, columnspan=5, sticky='we', padx=6, pady=(8, 0))
        btns = ttk.Frame(edit)
        btns.pack(fill=tk.X, padx=8, pady=8)
        ttk.Button(btns, text='Add/Update', command=self.add_or_update_question).pack(side=tk.LEFT)
        ttk.Button(btns, text='Delete Selected', command=self.delete_selected_question).pack(side=tk.LEFT, padx=6)
        self.q_tree.bind('<<TreeviewSelect>>', self.populate_question_editor)

    def load_questions(self):
        path = filedialog.askopenfilename(title='Select Questions JSON', filetypes=[('JSON Files', '*.json')])
        if not path:
            return
        import json
        try:
            with open(path, 'r', encoding='utf-8') as f:
                self.questions = json.load(f)
            self._refresh_questions_table()
            messagebox.showinfo('Loaded', f'Loaded {len(self.questions)} questions.')
        except Exception as e:
            messagebox.showerror('Error', str(e))

    def save_questions(self):
        path = filedialog.asksaveasfilename(defaultextension='.json', filetypes=[('JSON Files', '*.json')])
        if path:
            try:
                import json
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(self.questions, f, indent=2, ensure_ascii=False)
                messagebox.showinfo('Saved', f'Saved to {path}')
            except Exception as e:
                messagebox.showerror('Error', str(e))

    def _refresh_questions_table(self):
        for record in self.q_tree.get_children():
            self.q_tree.delete(record)
        for question in self.questions:
            self.q_tree.insert('', tk.END, values=(question.get('id'), question.get('text'), question.get('difficulty'), question.get('topic')))

    def populate_question_editor(self, _event=None):
        sel = self.q_tree.selection()
        if not sel:
            return
        vals = self.q_tree.item(sel[0], 'values')
        self.q_id.set(vals[0])
        self.q_text.set(vals[1])
        self.q_diff.set(vals[2])
        self.q_topic.set(vals[3])

    def add_or_update_question(self):
        try:
            qid = int(self.q_id.get())
        except Exception:
            messagebox.showerror('Invalid', 'ID must be an integer.')
            return
        question = {'id': qid, 'text': self.q_text.get().strip(), 'difficulty': self.q_diff.get(), 'topic': self.q_topic.get().strip() or 'general'}
        if not question['text']:
            messagebox.showerror('Invalid', 'Question text is required.')
            return
        replaced = False
        for index, existing in enumerate(self.questions):
            if existing.get('id') == qid:
                self.questions[index] = question
                replaced = True
                break
        if not replaced:
            self.questions.append(question)
        self._refresh_questions_table()

    def delete_selected_question(self):
        sel = self.q_tree.selection()
        if not sel:
            return
        vals = self.q_tree.item(sel[0], 'values')
        qid = int(vals[0])
        self.questions = [question for question in self.questions if question.get('id') != qid]
        self._refresh_questions_table()

    def _build_template_tab(self):
        frm = ttk.Frame(self.tab_template)
        frm.pack(fill=tk.BOTH, expand=True)
        left = ttk.Frame(frm)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        right = ttk.Frame(frm)
        right.pack(side=tk.LEFT, fill=tk.Y)
        ttk.Label(left, text='Assignment Title').pack(anchor='w')
        ttk.Entry(left, textvariable=self.assignment_title).pack(fill=tk.X, pady=(0, 8))
        ttk.Label(left, text='Instructions (one or more lines)').pack(anchor='w')
        txt = tk.Text(left, height=10)
        txt.pack(fill=tk.BOTH, expand=True)
        txt.insert('1.0', self.assignment_instructions.get())

        def sync_instr(_e=None):
            self.assignment_instructions.set(txt.get('1.0', tk.END).strip())
        txt.bind('<<Modified>>', lambda e: (txt.edit_modified(0), sync_instr()))
        ttk.Label(left, text='Footer').pack(anchor='w', pady=(8, 0))
        ttk.Entry(left, textvariable=self.assignment_footer).pack(fill=tk.X)
        logo_frame = ttk.LabelFrame(right, text='Branding')
        logo_frame.pack(fill=tk.Y)
        ttk.Button(logo_frame, text='Choose Logo', command=self.choose_logo).pack(padx=10, pady=10)
        self.logo_preview = ttk.Label(logo_frame, text='(logo preview)')
        self.logo_preview.pack(padx=10, pady=10)
        self._load_logo_preview()

    def choose_logo(self):
        path = filedialog.askopenfilename(title='Select Logo Image', filetypes=[('Images', '*.png;*.jpg;*.jpeg')])
        if not path:
            return
        self.logo_path = path
        self._load_logo_preview()

    def _load_logo_preview(self):
        try:
            img = Image.open(self.logo_path).resize((140, 140))
            self._logo_imgtk = ImageTk.PhotoImage(img)
            self.logo_preview.configure(image=self._logo_imgtk, text='')
        except Exception:
            self.logo_preview.configure(image='', text='No logo')

    def _build_rubric_tab(self):
        top = ttk.Frame(self.tab_rubric)
        top.pack(fill=tk.X, pady=6)
        ttk.Button(top, text='Add Criterion', command=self.add_rubric_row).pack(side=tk.LEFT)
        ttk.Button(top, text='Delete Selected', command=self.delete_rubric_row).pack(side=tk.LEFT, padx=6)
        cols = ('criterion', 'points')
        self.rubric_tree = ttk.Treeview(self.tab_rubric, columns=cols, show='headings', height=16)
        for c in cols:
            self.rubric_tree.heading(c, text=c.capitalize())
            self.rubric_tree.column(c, width=400 if c == 'criterion' else 120, anchor='center')
        self.rubric_tree.pack(fill=tk.BOTH, expand=True)
        editor = ttk.Frame(self.tab_rubric)
        editor.pack(fill=tk.X, pady=6)
        self.r_crit = tk.StringVar()
        self.r_pts = tk.StringVar()
        ttk.Label(editor, text='Criterion').grid(row=0, column=0, sticky='w')
        ttk.Entry(editor, textvariable=self.r_crit, width=60).grid(row=0, column=1, padx=6)
        ttk.Label(editor, text='Points').grid(row=0, column=2, sticky='w')
        ttk.Entry(editor, textvariable=self.r_pts, width=10).grid(row=0, column=3, padx=6)
        ttk.Button(editor, text='Add/Update', command=self.add_update_rubric).grid(row=0, column=4, padx=6)
        self.rubric_tree.bind('<<TreeviewSelect>>', self.populate_rubric_editor)

    def add_rubric_row(self):
        self.rubric_tree.insert('', tk.END, values=('Clarity of Answers', '5'))

    def delete_rubric_row(self):
        for sel in self.rubric_tree.selection():
            self.rubric_tree.delete(sel)

    def populate_rubric_editor(self, _event=None):
        sel = self.rubric_tree.selection()
        if not sel:
            return
        vals = self.rubric_tree.item(sel[0], 'values')
        self.r_crit.set(vals[0])
        self.r_pts.set(vals[1])

    def add_update_rubric(self):
        crit = self.r_crit.get().strip()
        try:
            pts = float(self.r_pts.get())
        except Exception:
            messagebox.showerror('Invalid', 'Points must be a number.')
            return
        sel = self.rubric_tree.selection()
        if sel:
            self.rubric_tree.item(sel[0], values=(crit, pts))
        else:
            self.rubric_tree.insert('', tk.END, values=(crit, pts))

    def _collect_rubric(self):
        items = []
        for iid in self.rubric_tree.get_children():
            c, p = self.rubric_tree.item(iid, 'values')
            items.append({'criterion': str(c), 'points': float(p)})
        return items

    def _build_generate_tab(self):
        top = ttk.Frame(self.tab_generate)
        top.pack(fill=tk.X, pady=6)
        ttk.Button(top, text='Preview First Student', command=self.preview_first_student).pack(side=tk.LEFT)
        ttk.Button(top, text='Generate PDFs for All', command=self.generate_pdfs_all).pack(side=tk.LEFT, padx=8)
        self.preview_txt = tk.Text(self.tab_generate, height=26)
        self.preview_txt.pack(fill=tk.BOTH, expand=True, pady=6)

    def _load_defaults(self):
        try:
            df = pd.read_csv(os.path.join(DATA_DIR, 'students.csv'))
            self.students_df = df
            self._refresh_students_table()
        except Exception:
            pass
        try:
            import json
            with open(os.path.join(DATA_DIR, 'questions.json'), 'r', encoding='utf-8') as f:
                self.questions = json.load(f)
            self._refresh_questions_table()
        except Exception:
            pass

    def choose_export_dir(self):
        path = filedialog.askdirectory(title='Select Export Folder')
        if path:
            self.export_dir = path
            self.export_lbl.configure(text=self.export_dir)

    def _select_questions_for_student(self, student_seed: int):
        questions = self.questions
        topic = self.topic_filter.get().strip().lower()
        if topic:
            questions = [question for question in questions if str(question.get('topic', '')).lower().find(topic) >= 0]
        easy = [question for question in questions if question.get('difficulty') == 'easy']
        med = [question for question in questions if question.get('difficulty') == 'medium']
        hard = [question for question in questions if question.get('difficulty') == 'hard']
        rnd = random.Random(student_seed)

        def pick(arr, n):
            return rnd.sample(arr, k=min(n, len(arr))) if arr else []
        selection = pick(easy, self.count_easy.get()) + pick(med, self.count_medium.get()) + pick(hard, self.count_hard.get())
        rnd.shuffle(selection)
        return selection

    def _meta(self):
        return {'title': self.assignment_title.get().strip() or 'Assignment', 'instructions': self.assignment_instructions.get().strip(), 'footer': self.assignment_footer.get().strip(), 'date': datetime.now().strftime('%d %b %Y')}

    def preview_first_student(self):
        if self.students_df.empty:
            messagebox.showwarning('No students', 'Load students first.')
            return
        student = self.students_df.iloc[0].to_dict()
        selected = self._select_questions_for_student(12345)
        rubric = self._collect_rubric()
        meta = self._meta()
        lines = [f"{meta['title']}", f"Name: {student.get('name')}   Roll: {student.get('roll')}   Class: {student.get('class')}-{student.get('section')}", '', 'Instructions:', meta['instructions'], '', 'Questions:']
        for index, question in enumerate(selected, 1):
            lines.append(f"{index}. {question.get('text')}  [{question.get('difficulty', '-')}]")
        if rubric:
            lines.append('')
            lines.append('Grading Rubric:')
            total = 0
            for record in rubric:
                lines.append(f"- {record['criterion']}  ({record['points']} pts)")
                total += record['points']
            lines.append(f'Total Points: {total}')
        if meta['footer']:
            lines.append('')
            lines.append(meta['footer'])
        self.preview_txt.delete('1.0', tk.END)
        self.preview_txt.insert('1.0', '\n'.join(lines))

    def generate_pdfs_all(self):
        if self.students_df.empty:
            messagebox.showwarning('No students', 'Load students first.')
            return
        if not self.questions:
            messagebox.showwarning('No questions', 'Load questions first.')
            return
        rubric = self._collect_rubric()
        meta = self._meta()
        ensure_dir(self.export_dir)
        common_questions = self._select_questions_for_student(12345)
        count = 0
        for _, srow in self.students_df.iterrows():
            student = srow.to_dict()
            selected = common_questions
            filename = f"{student.get('roll', '')}_{student.get('name', 'student').replace(' ', '_')}.pdf"
            outpath = os.path.join(self.export_dir, filename)
            try:
                render_assignment_pdf(student=student, questions=selected, rubric=rubric, meta=meta, logo_path=self.logo_path if os.path.exists(self.logo_path) else None, output_path=outpath)
                count += 1
            except Exception as e:
                print('Failed for', student, '->', e)
        messagebox.showinfo('Done', f'Generated {count} PDFs in:\n{self.export_dir}')
if __name__ == '__main__':
    app = App()
    app.mainloop()
