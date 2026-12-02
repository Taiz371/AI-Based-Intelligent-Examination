# AI-Based Intelligent Examination Platform with Automated Proctoring

An AI-powered online examination platform designed to simplify examination management, automate question generation and evaluation, and improve examination integrity through intelligent AI-based proctoring.

The platform provides separate portals for students, teachers, and administrators, enabling users to create examinations, conduct online tests, monitor student activities, evaluate performance, and analyze examination results.

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Project Objectives](#project-objectives)
3. [Key Features](#key-features)
4. [Project Milestones](#project-milestones)
5. [Technology Stack](#technology-stack)
6. [System Architecture](#system-architecture)
7. [Project Structure](#project-structure)
8. [User Roles](#user-roles)
9. [AI Integration](#ai-integration)
10. [Automated Proctoring](#automated-proctoring)
11. [Examination Workflow](#examination-workflow)
12. [Installation and Setup](#installation-and-setup)
13. [Environment Configuration](#environment-configuration)
14. [Running the Application](#running-the-application)
15. [Database and Migrations](#database-and-migrations)
16. [Testing](#testing)
17. [Security](#security)
18. [Future Enhancements](#future-enhancements)
19. [Contributing](#contributing)
20. [License](#license)

---

## 1. Project Overview

The AI-Based Intelligent Examination Platform is a web-based examination management system that combines Artificial Intelligence, automated assessment, and browser-based monitoring.

Traditional examination systems often require teachers to manually prepare questions, evaluate answer sheets, manage examination schedules, and monitor students during examinations.

This project aims to reduce these challenges by introducing intelligent automation.

The system enables teachers to generate examination questions using AI, assign examinations to students, monitor examination sessions, evaluate answers, and analyze student performance.

Students can register, log in, attend assigned examinations, practice questions, and view their results.

The platform also integrates automated proctoring technologies to detect suspicious activities during online examinations.

---

## 2. Project Objectives

The main objectives of this project are:

- Develop an intelligent online examination platform.
- Automate examination question generation using AI.
- Provide separate dashboards for students, teachers, and administrators.
- Simplify examination creation and management.
- Automate objective-question evaluation.
- Support teacher evaluation of written answers.
- Monitor student activities during online examinations.
- Detect suspicious examination behavior.
- Generate examination reports and performance statistics.
- Improve examination transparency and integrity.

---

## 3. Key Features

### 3.1 Student Portal

- Student registration and login.
- Student dashboard.
- View assigned examinations.
- View upcoming and completed examinations.
- Examination instructions and rules.
- Camera verification before starting an examination.
- Online examination interface.
- Examination timer.
- Automatic answer saving.
- Question navigation.
- Mark questions for review.
- Submit examinations.
- View examination results.
- AI-powered practice examinations.
- View practice performance.

### 3.2 Teacher Portal

- Teacher registration and login.
- Teacher dashboard.
- Create and manage examinations.
- Edit examination details.
- Add and manage questions.
- AI-powered question generation.
- Configure examination duration and marks.
- Assign examinations to students.
- Publish and close examinations.
- View student submissions.
- Evaluate written answers.
- Provide feedback.
- View examination statistics.
- Export examination results to CSV.
- Monitor suspicious examination activities.
- Manage teacher profile information.

### 3.3 Administrator Portal

- Administrative dashboard.
- User management.
- View and manage registered users.
- Access Django administration.
- Manage examination-related records.

### 3.4 AI-Based Assessment

- AI-generated examination questions.
- Multiple-choice question generation.
- Short-answer question generation.
- Difficulty-based question generation.
- AI-powered practice assessments.
- Automatic evaluation of objective questions.
- Performance analysis.

### 3.5 Automated Proctoring

- Face detection.
- Multiple-person detection.
- Gaze and head-position monitoring.
- Phone detection.
- Electronic gadget detection.
- Browser tab-switch detection.
- Window focus monitoring.
- Fullscreen exit detection.
- Examination session monitoring.
- Suspicious activity logging.
- Suspicion score calculation.
- Teacher examination integrity reports.

---

## 4. Project Milestones

The project is organized into three development milestones.

### Milestone 1 – Initial Development

The first milestone establishes the foundation of the intelligent examination platform.

Main areas:

- Initial examination system development.
- AI integration experiments.
- Question-generation functionality.
- Initial backend development.
- Basic examination management.
- Initial implementation tasks.

### Milestone 2 – Examination Management and Proctoring

The second milestone expands the examination platform.

Main areas:

- Django-based examination management.
- Student and teacher portals.
- Examination creation and editing.
- Question management.
- Student assignment management.
- Examination result management.
- Automated proctoring implementation.
- Browser-based examination monitoring.

### Milestone 3 – Advanced Platform Development

The third milestone introduces an improved examination and teacher management experience.

Main areas:

- Improved student examination workflow.
- Advanced automated proctoring.
- Teacher dashboard improvements.
- Teacher profile management.
- Student performance monitoring.
- Examination result analysis.
- Written-answer evaluation.
- CSV result export.
- Examination integrity reports.
- Improved ownership and access-control validation.
- Improved examination management operations.

**Milestone 3 is the latest development version included in this repository.**

---

## 5. Technology Stack

### Backend Technologies

- Python
- Django
- SQLite
- Django Authentication System
- Django ORM

### Frontend Technologies

- HTML5
- CSS3
- JavaScript
- Django Templates
- Tailwind CSS

### Artificial Intelligence

- OpenAI API
- Google Gemini API
- LangChain (used in the initial development requirements)

### Computer Vision and Proctoring

- TensorFlow.js
- MediaPipe Face Detection
- MediaPipe FaceMesh
- COCO-SSD Object Detection
- Browser APIs
- Webcam access

### Development Tools

- Visual Studio Code
- Git
- GitHub
- Python Virtual Environment

---

## 6. System Architecture

The application follows a Django-based web architecture.

The main components are:

**1. Frontend Layer**

Provides user interfaces for students, teachers, and administrators using HTML, CSS, JavaScript, and Django templates.

**2. Backend Layer**

Handles authentication, examination management, question generation, answer submission, grading, and application logic.

**3. Database Layer**

SQLite stores application data, including users, examinations, questions, assignments, responses, and proctoring events.

**4. AI Integration Layer**

Connects the application to OpenAI and Google Gemini for AI-powered question generation.

**5. Proctoring Layer**

Uses browser-based computer vision and browser activity signals to monitor examination sessions.

---

## 7. Project Structure

The project is organized into three major development milestones, along with the Python virtual environment, configuration files, documentation, and internship completion report.

```text
AI Based Intelligent Examination/
│
├── .venv/
│   ├── etc/
│   ├── Include/
│   ├── Lib/
│   ├── Scripts/
│   ├── share/
│   ├── .gitignore
│   └── pyvenv.cfg
│
├── milestone_1/
│   │
│   ├── Milestone_2/
│   │   ├── Backend/
│   │   ├── backend_project/
│   │   ├── exam_app/
│   │   ├── Frontend/
│   │   ├── .gitignore
│   │   ├── db.sqlite3
│   │   ├── manage.py
│   │   └── PROCTORING_NOTES.md
│   │
│   ├── .gitignore
│   ├── requirements.txt
│   ├── task1.py
│   ├── Task2.py
│   ├── task3.py
│   ├── task4.py
│   └── task5.py
│
├── Milestone_2/
│
├── Milestone_3/
│   │
│   ├── Backend/
│   │   └── Django backend application
│   │
│   ├── Frontend/
│   │   └── Frontend templates and interface
│   │
│   ├── .gitignore
│   ├── PROCTORING_NOTES.md
│   └── TEACHER_PORTAL_NOTES.md
│
├── .env
├── .gitignore
├── README.md
│
└── Taiz_Uddin_Internship_Completion_Report.docx
```

### Folder Description

| Folder/File | Description |
|---|---|
| `.venv/` | Python virtual environment and installed dependencies |
| `milestone_1/` | Initial project development and Python tasks |
| `milestone_1/Milestone_2/` | Nested second-milestone implementation |
| `Milestone_2/` | Separate second-milestone directory |
| `Milestone_3/` | Latest development milestone |
| `Backend/` | Backend application |
| `Frontend/` | Frontend application |
| `exam_app/` | Django examination application |
| `backend_project/` | Django project configuration |
| `db.sqlite3` | SQLite database |
| `manage.py` | Django management utility |
| `requirements.txt` | Python dependencies |
| `.env` | Environment variables and API credentials |
| `README.md` | Main project documentation |
| `PROCTORING_NOTES.md` | Proctoring documentation |
| `TEACHER_PORTAL_NOTES.md` | Teacher portal documentation |
| `Taiz_Uddin_Internship_Completion_Report.docx` | Internship completion report |


## 8. User Roles

### Student

Students can:

- Create an account.
- Log in securely.
- View assigned tests.
- Attend examinations.
- Complete practice assessments.
- View examination results.
- Track their performance.

### Teacher

Teachers can:

- Create examinations.
- Generate questions using AI.
- Assign tests to students.
- Manage examination questions.
- Monitor student examination activities.
- Evaluate written answers.
- Review student performance.
- Download examination reports.

### Administrator

Administrators can:

- Manage users.
- Access administrative functionality.
- Manage application records.

---

## 9. AI Integration

The application integrates AI services to simplify examination preparation.

### OpenAI Integration

The platform uses the OpenAI API with the GPT-4o-mini model for generating examination questions.

### Google Gemini Integration

Google Gemini is used as a fallback AI provider when OpenAI is unavailable or fails.

### Question Generation Process

1. The teacher selects an examination topic.
2. The teacher specifies the difficulty level.
3. The teacher selects the number of MCQs and short-answer questions.
4. The backend generates an AI prompt.
5. The AI provider generates questions.
6. The response is parsed as JSON.
7. Generated questions can be added to the examination.

The AI service attempts OpenAI first and then Google Gemini.

---

## 10. Automated Proctoring

The platform implements browser-based automated examination monitoring.

### Face Detection

Detects whether a student is present during the examination.

### Multiple-Person Detection

Identifies when more than one person appears in the camera frame.

### Gaze Monitoring

Uses facial landmarks and iris positioning to identify sustained looking away from the examination screen.

### Phone Detection

Uses object detection to identify mobile phones during examinations.

### Electronic Gadget Detection

Monitors detected objects such as laptops, monitors, keyboards, mice, and books.

### Browser Activity Monitoring

Records examination-related browser events, including:

- Tab switching.
- Window losing focus.
- Window gaining focus.
- Fullscreen exit.
- Page reload.

### Suspicion Scoring

Suspicious events are recorded and assigned weighted scores.

Teachers can review:

- Suspicion scores.
- Event breakdowns.
- Proctoring timelines.
- Examination integrity alerts.

**Privacy note:** Proctoring analysis runs in the student's browser. The documented implementation records small event records rather than uploading examination video to the server.

Proctoring signals are intended to support teacher review and should not independently determine examination marks.

---

## 11. Examination Workflow

### Teacher Workflow

1. Register or log in.
2. Open the teacher dashboard.
3. Create a new examination.
4. Add questions manually or generate questions using AI.
5. Configure examination settings.
6. Assign students.
7. Publish the examination.
8. Monitor examination submissions.
9. Review student performance.
10. Evaluate written answers.
11. Finalize examination results.

### Student Workflow

1. Register or log in.
2. Open the student dashboard.
3. View assigned examinations.
4. Open examination instructions.
5. Complete the camera verification.
6. Accept examination rules.
7. Start the examination.
8. Answer questions.
9. Submit the examination.
10. View examination results when available.

---

## 12. Installation and Setup

Follow these instructions to run the project locally.

### Prerequisites

Install the following:

- Python 3.10 or a compatible version.
- Visual Studio Code.
- Git (optional).
- A modern web browser.
- Internet connection for AI services and browser-based model loading.

### Step 1: Download the Repository

Download and extract the project ZIP file, or clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Replace the URL with your actual GitHub repository URL.

### Step 2: Open the Project

Open the extracted project folder in Visual Studio Code.

### Step 3: Navigate to Milestone 3 Backend

```bash
cd Milestone_3/Backend
```

### Step 4: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 5: Activate the Virtual Environment

For Windows:

```bash
venv\Scripts\activate
```

For macOS/Linux:

```bash
source venv/bin/activate
```

### Step 6: Install Dependencies

The Milestone 3 directory does not include its own requirements.txt file.

Install the main dependencies:

```bash
pip install Django openai google-genai python-dotenv
```

If additional missing-module errors appear, install the corresponding dependencies.

---

## 13. Environment Configuration

The application uses environment variables for AI API credentials.

Create a `.env` file in the repository root directory.

Example:

```env
OPENAI_API_KEY=your_openai_api_key
GEMINI_API_KEY=your_gemini_api_key
```

Replace the placeholder values with your actual API keys.

The AI service checks OpenAI first and falls back to Gemini.

**Important:**

- Never publish API keys on GitHub.
- Do not share your `.env` file.
- Add `.env` to `.gitignore`.
- Use environment variables for sensitive configuration.

---

## 14. Running the Application

After installing dependencies and configuring the environment, navigate to:

```bash
cd Milestone_3/Backend
```

Run database migrations:

```bash
python manage.py migrate
```

Start the Django development server:

```bash
python manage.py runserver
```

Open the application in your browser:

```text
http://127.0.0.1:8000/
```

The Django development server will host the examination platform locally.

For camera access, use localhost or an HTTPS deployment.

---

## 15. Database and Migrations

The project uses SQLite as its database.

The database manages:

- Student accounts.
- Teacher accounts.
- Examination records.
- Questions and options.
- Student assignments.
- Examination responses.
- Proctoring events.
- Teacher profile information.

To apply database migrations:

```bash
python manage.py migrate
```

To create a Django administrator account:

```bash
python manage.py createsuperuser
```

To access Django administration:

```text
http://127.0.0.1:8000/django-admin/
```

---

## 16. Testing

The project includes Django application tests in Milestone 3.

Run the tests using:

```bash
python manage.py test exam_app
```

Before testing, ensure that the database migrations have been applied.

---

## 17. Security

The application includes several security-related implementations:

- Django authentication.
- CSRF protection.
- Teacher examination ownership validation.
- Examination access validation.
- Password validation during registration.
- Session-based examination monitoring.
- Server-side examination event recording.
- Protection against unauthorized examination modifications.

For production deployment, additional configuration is required.

This includes:

- Setting DEBUG to False.
- Configuring ALLOWED_HOSTS.
- Using a secure SECRET_KEY.
- Enforcing HTTPS.
- Protecting environment variables.
- Configuring production database settings.
- Reviewing camera and data privacy requirements.

---

## 18. Future Enhancements

Potential future improvements include:

- Advanced AI-based answer evaluation.
- Handwriting recognition.
- Photo-based answer extraction.
- Advanced examination analytics.
- Question performance insights.
- More detailed student performance reports.
- Improved AI feedback generation.
- Enhanced examination integrity analysis.
- Cloud database integration.
- Production deployment.
- Mobile-friendly examination experience.

These are proposed enhancements and are not all implemented in the current repository.

---

## 19. Contributing

Contributions and suggestions are welcome.

To contribute:

1. Fork the repository.
2. Create a new branch.
3. Implement your changes.
4. Test your implementation.
5. Commit your changes.
6. Submit a pull request.

---

## 20. License

A separate open-source license was not identified in the supplied project files.

Add an appropriate LICENSE file before distributing the project under an open-source license.

---

## Project Summary

The AI-Based Intelligent Examination Platform combines artificial intelligence, automated examination management, student performance evaluation, and browser-based proctoring into one integrated web application.

The project aims to make online examinations more efficient, manageable, and transparent by reducing manual work and providing intelligent tools for teachers and students.

**Technologies:** Python | Django | SQLite | OpenAI | Google Gemini | JavaScript | TensorFlow.js | MediaPipe

**Latest Development Version:** Milestone 3
