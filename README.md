# Task Management API

A RESTful Task Management API built with Python, FastAPI, and PostgreSQL. The application provides secure user authentication and allows users to manage their personal tasks through CRUD operations.

## Features

- User registration and login.
- Secure password hashing using Argon2.
- JWT-based authentication.
- Create, retrieve, update, partially update, and delete tasks.
- User-specific task ownership and access control.
- PostgreSQL database integration.
- Database connection pooling.
- Input validation using Pydantic.
- Database error handling.
- Automated testing with Pytest.

## Technologies Used

- **Python** – Backend programming language.
- **FastAPI** – API framework.
- **PostgreSQL** – Relational database.
- **Psycopg** – PostgreSQL database adapter.
- **Psycopg Pool** – Database connection pooling.
- **PyJWT** – JSON Web Token authentication.
- **pwdlib / Argon2** – Password hashing.
- **Pydantic** – Data validation.
- **Pytest** – Automated testing.
- **python-dotenv** – Environment variable management.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/V1ctor-o/task-management-api.git
cd task-management-api
```

### 2. Create and activate a virtual environment

Windows:

```powershell
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install fastapi uvicorn "psycopg[binary,pool]" python-dotenv "pwdlib[argon2]" PyJWT pytest httpx
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
DB_NAME=your_database_name
DB_PASSWORD=your_database_password
JWT_SECRET=your_secret_key
```

Replace the placeholder values with your local PostgreSQL database details and a securely generated JWT secret.

Never commit your `.env` file to GitHub.

### 5. Run the application

```bash
uvicorn main:app --reload
```

The API will be available at:

`http://127.0.0.1:8000`

## API Documentation

FastAPI automatically generates interactive API documentation.

Once the server is running, visit:

`http://127.0.0.1:8000/docs`

Use Swagger UI to explore and test the available endpoints.

## Authentication

The API uses JWT-based authentication.

1. Register an account.
2. Log in using your credentials.
3. Receive an access token.
4. Include the token in the Authorization header when accessing protected endpoints.

Authentication header format:

```text
Authorization: Bearer YOUR_ACCESS_TOKEN
```

Passwords are hashed before storage, and users can only access their own tasks.

## Running Tests

Run the automated test suite with:

```bash
pytest -v
```

The test suite covers CRUD operations, authentication, access control, validation, and database error handling.

## Author

GitHub: [V1ctor-o](https://github.com/V1ctor-o)