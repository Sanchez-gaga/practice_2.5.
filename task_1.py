import sqlite3
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class Student:
    first_name: str
    last_name: str
    patronymic: str
    group: str
    grades: List[int]  

    def average_grade(self) -> float:
        return sum(self.grades) / len(self.grades) if self.grades else 0.0

DB_NAME = "students.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                patronymic TEXT NOT NULL,
                group_name TEXT NOT NULL,
                grade1 INTEGER,
                grade2 INTEGER,
                grade3 INTEGER,
                grade4 INTEGER
            )
        """)
        conn.commit()

def add_student_to_db(student: Student) -> int:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO students (first_name, last_name, patronymic, group_name, grade1, grade2, grade3, grade4)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (student.first_name, student.last_name, student.patronymic, student.group,
              *student.grades))
        conn.commit()
        return cursor.lastrowid

def get_all_students() -> List[tuple]:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students")
        return cursor.fetchall()

def get_student_by_id(student_id: int) -> Optional[tuple]:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        return cursor.fetchone()

def update_student_in_db(student_id: int, student: Student) -> bool:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE students
            SET first_name = ?, last_name = ?, patronymic = ?, group_name = ?,
                grade1 = ?, grade2 = ?, grade3 = ?, grade4 = ?
            WHERE id = ?
        """, (student.first_name, student.last_name, student.patronymic, student.group,
              *student.grades, student_id))
        conn.commit()
        return cursor.rowcount > 0

def delete_student_from_db(student_id: int) -> bool:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM students WHERE id = ?", (student_id,))
        conn.commit()
        return cursor.rowcount > 0

def get_average_by_group(group: str) -> float:
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT grade1, grade2, grade3, grade4 FROM students WHERE group_name = ?
        """, (group,))
        rows = cursor.fetchall()
        if not rows:
            return 0.0
        total_sum = 0
        total_count = 0
        for row in rows:
            grades = [g for g in row if g is not None]
            total_sum += sum(grades)
            total_count += len(grades)
        return total_sum / total_count if total_count else 0.0

def input_student_data() -> Student:
    print("Введите данные студента:")
    first_name = input("Имя: ").strip()
    last_name = input("Фамилия: ").strip()
    patronymic = input("Отчество: ").strip()
    group = input("Группа: ").strip()
    grades = []
    print("Введите 4 оценки (целые числа):")
    for i in range(4):
        while True:
            try:
                grade = int(input(f"Оценка {i+1}: ").strip())
                if 1 <= grade <= 5:
                    grades.append(grade)
                    break
                else:
                    print("Оценка должна быть от 1 до 5.")
            except ValueError:
                print("Введите целое число.")
    return Student(first_name, last_name, patronymic, group, grades)

def input_student_id() -> int:
    while True:
        try:
            student_id = int(input("Введите ID студента: ").strip())
            return student_id
        except ValueError:
            print("ID должен быть числом.")

def add_student():
    print("\n--- Добавление нового студента ---")
    student = input_student_data()
    student_id = add_student_to_db(student)
    print(f"Студент успешно добавлен с ID {student_id}.\n")

def view_all_students():
    print("\n--- Список всех студентов ---")
    students = get_all_students()
    if not students:
        print("Студентов нет.\n")
        return
    for row in students:
        (sid, fn, ln, pat, grp, g1, g2, g3, g4) = row
        grades = [g for g in (g1, g2, g3, g4) if g is not None]
        avg = sum(grades)/len(grades) if grades else 0
        print(f"ID: {sid} | {ln} {fn} {pat} | Группа: {grp} | Оценки: {grades} | Ср.балл: {avg:.2f}")
    print()

def view_one_student():
    print("\n Просмотр одного студента ")
    student_id = input_student_id()
    row = get_student_by_id(student_id)
    if not row:
        print(f"Студент с ID {student_id} не найден.\n")
        return
    (sid, fn, ln, pat, grp, g1, g2, g3, g4) = row
    grades = [g for g in (g1, g2, g3, g4) if g is not None]
    avg = sum(grades)/len(grades) if grades else 0
    print(f"ID: {sid}")
    print(f"ФИО: {ln} {fn} {pat}")
    print(f"Группа: {grp}")
    print(f"Оценки: {grades}")
    print(f"Средний балл: {avg:.2f}\n")

def edit_student():
    print("\n Редактирование студента ")
    student_id = input_student_id()
    row = get_student_by_id(student_id)
    if not row:
        print(f"Студент с ID {student_id} не найден.\n")
        return
    print("Текущие данные студента:")
    (sid, fn, ln, pat, grp, g1, g2, g3, g4) = row
    print(f"Имя: {fn}, Фамилия: {ln}, Отчество: {pat}, Группа: {grp}, Оценки: {g1},{g2},{g3},{g4}")
    print("Введите новые данные (оставьте поле пустым, чтобы не менять):")
    new_fn = input(f"Имя [{fn}]: ").strip()
    new_ln = input(f"Фамилия [{ln}]: ").strip()
    new_pat = input(f"Отчество [{pat}]: ").strip()
    new_grp = input(f"Группа [{grp}]: ").strip()

    new_grades = []
    for i, old in enumerate([g1, g2, g3, g4]):
        val = input(f"Оценка {i+1} [{old}]: ").strip()
        if val == "":
            new_grades.append(old)
        else:
            try:
                grade = int(val)
                if 1 <= grade <= 5:
                    new_grades.append(grade)
                else:
                    print("Некорректная оценка, оставляем старую.")
                    new_grades.append(old)
            except ValueError:
                print("Некорректный ввод, оставляем старую оценку.")
                new_grades.append(old)

    updated_student = Student(
        first_name=new_fn if new_fn else fn,
        last_name=new_ln if new_ln else ln,
        patronymic=new_pat if new_pat else pat,
        group=new_grp if new_grp else grp,
        grades=new_grades
    )
    if update_student_in_db(student_id, updated_student):
        print("Данные студента обновлены.\n")
    else:
        print("Ошибка при обновлении.\n")

def delete_student():
    print("\n Удаление студента ")
    student_id = input_student_id()
    if delete_student_from_db(student_id):
        print(f"Студент с ID {student_id} удалён.\n")
    else:
        print(f"Студент с ID {student_id} не найден.\n")

def show_group_average():
    print("\n Средний балл по группе ")
    group = input("Введите название группы: ").strip()
    avg = get_average_by_group(group)
    if avg == 0.0:
        print(f"В группе '{group}' нет студентов или средний балл 0.\n")
    else:
        print(f"Средний балл группы '{group}': {avg:.2f}\n")

def main():
    init_db()
    while True:
        print("\n Управление студентами ")
        print("1. Добавить студента")
        print("2. Просмотреть всех студентов")
        print("3. Просмотреть одного студента (со средним баллом)")
        print("4. Редактировать студента")
        print("5. Удалить студента")
        print("6. Просмотреть средний балл по группе")
        print("0. Выход")
        choice = input("Выберите действие: ").strip()
        if choice == "1":
            add_student()
        elif choice == "2":
            view_all_students()
        elif choice == "3":
            view_one_student()
        elif choice == "4":
            edit_student()
        elif choice == "5":
            delete_student()
        elif choice == "6":
            show_group_average()
        elif choice == "0":
            print("До свидания!")
            break
        else:
            print("Неверный выбор. Тебе друг справку бы.")

if __name__ == "__main__":
    main()