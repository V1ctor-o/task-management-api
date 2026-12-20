from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import psycopg
from psycopg.rows import dict_row
import os
from dotenv import load_dotenv
from pwdlib import PasswordHash
import jwt
from datetime import datetime, timezone, timedelta

password_hash = PasswordHash.recommended()

bearer_scheme = HTTPBearer()

def get_current_user(credentials:HTTPAuthorizationCredentials = Depends(bearer_scheme)):
    token = credentials.credentials
    payload = verify_token(token)
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid authentication credentials"
        )

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, username, email FROM users
            where id = %s
        """, (user_id,))

        current_user = cursor.fetchone()

        if current_user is None:
            raise HTTPException(
                status_code=401,
                detail="User not found"
            )

    finally:
        cursor.close()

    return current_user

def verify_token(token: str):
    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"]
        )
        return payload
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET")


connection = psycopg.connect(
    dbname=os.getenv("DB_NAME"),
    user="postgres",
    password=os.getenv("DB_PASSWORD"),
    host="localhost",
    port=5432,
    row_factory=dict_row
)

print("Connected to PostgreSQL successfully!")


cursor = connection.cursor()
cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        hashed_password TEXT NOT NULL
    )
    """)


cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        title TEXT NOT NULL,
        completed BOOLEAN DEFAULT FALSE
    )
    """)

cursor.execute("""
    ALTER TABLE tasks
    ADD COLUMN IF NOT EXISTS user_id INTEGER REFERENCES users(id)
""")

cursor.execute("""
    ALTER TABLE tasks
    ALTER COLUMN user_id SET NOT NULL
""")

connection.commit()
cursor.close()
print("Users and tasks tables created successfully!")

app = FastAPI()

class UserCreate(BaseModel):
    username: str
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class Task(BaseModel):
    title: str
    completed: bool

class TaskUpdate(BaseModel):
    title: str | None = None
    completed: bool | None = None


#registering
@app.post("/register", status_code=201)
def register_user(user: UserCreate):
    hashed_password = password_hash.hash(user.password)
    cursor = connection.cursor()
    try:
        cursor.execute("""
            INSERT INTO users (username, email, hashed_password)
            Values (%s, %s, %s)
            RETURNING id, username, email
            """, (user.username, user.email, hashed_password))
        new_user = cursor.fetchone()
            
        connection.commit()

    except psycopg.errors.UniqueViolation:
        connection.rollback()
        raise HTTPException(status_code=409, detail="Username or email already exists")

    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code=400, detail="Could not register user. Email may already exist.")

    finally:
        cursor.close()
    
    return {"message": "User registered successfully", "user": new_user}

#login user
@app.post("/Login", status_code=200)
def login_user(user: UserLogin):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            SELECT * FROM users
            where email = %s
        """, (user.email,))
        existing_user = cursor.fetchone()
        if existing_user is None:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        if not password_hash.verify(user.password, existing_user["hashed_password"]):
            raise HTTPException(status_code=401, detail="Invalid email or password")

    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code=500, detail="A database error occurred")

    finally:
        cursor.close()

    access_token = jwt.encode(
        {
            "sub": str(existing_user["id"]),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
        },
        JWT_SECRET,
        algorithm="HS256"
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }      


#creating tasks
@app.post("/tasks", status_code=201)
def create_task(task: Task, current_user: dict = Depends(get_current_user)):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            INSERT INTO tasks (title, completed, user_id)
            Values (%s, %s, %s)
            RETURNING *
            """, (task.title, task.completed, current_user["id"]))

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
def get_tasks(current_user: dict = Depends(get_current_user)):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            SELECT * FROM tasks
            where user_id = %s
        """, (current_user["id"],))
        tasks = cursor.fetchall()
    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code=500, detail="A database error occurred")
    finally:
        cursor.close()

    return tasks


#to get a particular task using their id
@app.get("/tasks/{task_id}") 
def get_task(task_id: int, current_user: dict = Depends(get_current_user)):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            SELECT * FROM tasks
            Where id = (%s) AND user_id = %s
            """, (task_id, current_user["id"]))
        taskid = cursor.fetchone()

        if taskid is None:
            raise HTTPException(status_code=404, detail= "Task not found")

    except psycopg.Error:
        connection.rollback()
        raise HTTPException(status_code=500, detail="A database error occurred")
    finally:
        cursor.close()

    return {"task": taskid}



#to update tasks
@app.put("/tasks/{task_id}")
def update_task(task_id: int, updated_task: Task, current_user: dict = Depends(get_current_user)):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE tasks
            set title = (%s), completed = (%s)
            where id = (%s) AND user_id = (%s)
            RETURNING *
            """, (updated_task.title, updated_task.completed, task_id, current_user["id"]))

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
def delete_task(task_id: int, current_user: dict = Depends(get_current_user)):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            DELETE from tasks
            Where id = (%s) AND user_id = (%s)
            RETURNING *
            """, (task_id, current_user["id"]))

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
def task_update(task_id: int, task_to_update: TaskUpdate, current_user: dict = Depends(get_current_user)):
    cursor = connection.cursor()
    try:
        cursor.execute("""
            UPDATE tasks
            set title = COALESCE(%s, title), completed = COALESCE(%s, completed)
            Where id = (%s) AND user_id = (%s)
            RETURNING *
            """, (task_to_update.title, task_to_update.completed, task_id, current_user["id"]))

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

@app.get("/test-token")
def test_token(current_user: dict = Depends(get_current_user)):
    return {"user_data": current_user}

def test_cannot_read_another_users_task():
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO users (username, email, hashed_password)
            VALUES (%s, %s, %s)
            RETURNING id
        """, ("fred_test", "fred_test@example.com", "test_hash"))

        fred_id = cursor.fetchone()["id"]

        cursor.execute("""
            INSERT INTO tasks (title, completed, user_id)
            VALUES (%s, %s, %s)
            RETURNING id
        """, ("Fred's private task", False, fred_id))

        fred_task_id = cursor.fetchone()["id"]
        connection.commit()

        response = client.get(f"/tasks/{fred_task_id}")

        assert response.status_code == 404
        assert response.json()["detail"] == "Task not found"

    finally:
        cursor.execute("DELETE FROM tasks WHERE user_id = %s", (fred_id,))
        cursor.execute("DELETE FROM users WHERE id = %s", (fred_id,))
        connection.commit()
        cursor.close()