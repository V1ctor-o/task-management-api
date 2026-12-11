from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg
from psycopg.rows import dict_row
import os
from dotenv import load_dotenv

load_dotenv()

connection = psycopg.connect(
    dbname="task_manager",
    user="postgres",
    password=os.getenv("DB_PASSWORD"),
    host="localhost",
    port=5432,
    row_factory=dict_row
)

print("Connected to PostgreSQL successfully!")

cursor = connection.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        title TEXT NOT NULL,
        completed BOOLEAN DEFAULT FALSE
    )
    """)

connection.commit()
cursor.close()

print("Tasks table created successfully!")

app = FastAPI()


class Task(BaseModel):
    title: str
    completed: bool

class TaskUpdate(BaseModel):
    title: str | None = None
    completed: bool | None = None


#creating tasks
@app.post("/tasks")
def create_task(task: Task):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            INSERT INTO tasks (title, completed)
            Values (%s, %s)
            RETURNING *
            """, (task.title, task.completed))

        new_task = cursor.fetchone()

        connection.commit()

    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code= 500, detail="A database error occurred")

    finally:
        cursor.close()

    return {"message": "task created successfully", "task": new_task}

@app.get("/")
def home():
    return {"message": "My first API is working!"}

@app.get("/about")
def about():
    return {"message":  "This is my Task Management API"}

#retrieving tasks
@app.get("/tasks")
def get_tasks():
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM tasks")
    tasks = cursor.fetchall()

    cursor.close()

    return tasks


#to get a particular task using their id
@app.get("/tasks/{task_id}") 
def get_task(task_id: int):
    cursor = connection.cursor()
    cursor.execute("""
        SELECT * FROM tasks
        Where id = (%s)
        """, (task_id,))
    taskid = cursor.fetchone()

    cursor.close()

    if taskid is None:
        raise HTTPException(status_code=404, detail= "Task not found")
    return {"task": taskid}



#to update tasks
@app.put("/tasks/{task_id}")
def update_task(task_id: int, updated_task: Task):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE tasks
            set title = (%s), completed = (%s)
            where id = (%s)
            RETURNING *
            """, (updated_task.title, updated_task.completed, task_id))

        updated_task = cursor.fetchone()
        connection.commit()

        if updated_task is None:
            raise HTTPException(status_code= 404, detail= "Task not found")


    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code= 500, detail= "A database error occurred")

    finally:
        cursor.close()

    return {"message": "Task has been updated successfully", "task": updated_task}


#delete task
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            DELETE from tasks
            Where id = (%s)
            RETURNING *
            """, (task_id,))

        deleted_task = cursor.fetchone()
        connection.commit()

        if deleted_task is None:
            raise HTTPException(status_code= 404, detail= "Task not found")


    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code= 500, detail= "A database error occurred")

    finally:
        cursor.close()

    return {"message": "Task has been deleted", "task": deleted_task}


#update a particular data not the whole data
@app.patch("/tasks/{task_id}")
def task_update(task_id: int, task_to_update: TaskUpdate):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE tasks
            set title = COALESCE(%s, title), completed = COALESCE(%s, completed)
            Where id = (%s)
            RETURNING *
            """, (task_to_update.title, task_to_update.completed, task_id))

        updated_task = cursor.fetchone()
        connection.commit()

        if updated_task is None:
            raise HTTPException(status_code= 404, detail= "Task not found")

    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code= 500, detail= "A database error occurred")

    finally:
        cursor.close()

    return {"message": "Task has been updated successfully", "task": updated_task}