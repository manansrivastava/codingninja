# backend/main.py
from pathlib import Path
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Import your domain models & agents (keep your existing imports)
from backend.models import StartRequest, AnswerRequest
from backend.agent import QuestionAgent, EvaluationAgent, ReportAgent, InterviewManager

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Load question bank (robust path resolution) ---
BASE_DIR = Path(__file__).resolve().parent.parent  # project root
DATA_FILE = BASE_DIR / "data" / "question_bank.json"


def load_questions():
    try:
        with DATA_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        # Log a helpful message (Render logs will show this)
        print(f"FATAL ERROR: {DATA_FILE} not found ({e}). Using fallback questions.")
        return [
            {"question": "Fallback question: What is a sample question?", "ideal_answer": "Sample answer"}
        ]


QUESTIONS = load_questions()

# --- Instantiate Agents ---
# Try to pass QUESTIONS into QuestionAgent if its constructor accepts it.
try:
    question_agent = QuestionAgent(QUESTIONS)  # try constructor with questions
except TypeError:
    # fallback: default constructor, then try to set common attributes/call loader
    question_agent = QuestionAgent()
    # try to set commonly used attribute names or call loader method if present
    if hasattr(question_agent, "questions"):
        try:
            setattr(question_agent, "questions", QUESTIONS)
        except Exception:
            pass
    if hasattr(question_agent, "question_bank"):
        try:
            setattr(question_agent, "question_bank", QUESTIONS)
        except Exception:
            pass
    if hasattr(question_agent, "load_questions_from_list"):
        try:
            question_agent.load_questions_from_list(QUESTIONS)
        except Exception:
            pass

# Other agents (unchanged)
evaluation_agent = EvaluationAgent()
report_agent = ReportAgent()

# A dictionary to store active InterviewManager instances
interview_sessions = {}


@app.post("/start")
async def start_interview(request: StartRequest):
    """Starts a new interview session using the QuestionAgent."""
    # Ask the question_agent for questions (assume method exists)
    try:
        # prefer a method if available
        if hasattr(question_agent, "get_interview_questions"):
            questions = question_agent.get_interview_questions()
        elif hasattr(question_agent, "questions"):
            questions = getattr(question_agent, "questions")
        else:
            # fallback to QUESTIONS loaded from file
            questions = QUESTIONS
    except Exception:
        questions = QUESTIONS

    manager = InterviewManager(
        candidate_name=request.name,
        candidate_id=request.candidate_id,
        questions=questions
    )
    interview_sessions[request.session_id] = manager

    first_question = manager.get_current_question()
    return {
        "introduction": f"Hello {request.name}! I'm your AI interviewer. Let's begin.",
        "question": first_question["question"]
    }


@app.post("/answer")
async def process_answer(request: AnswerRequest):
    """Processes an answer using the EvaluationAgent and ReportAgent."""
    manager = interview_sessions.get(request.session_id)
    if not manager:
        raise HTTPException(status_code=404, detail="Session not found.")
    if manager.is_finished():
        raise HTTPException(status_code=400, detail="Interview has already finished.")

    # 1. Get the current question
    current_question = manager.get_current_question()

    # 2. Use the EvaluationAgent to evaluate the answer
    user_answer = request.answer if request.answer is not None else ""
    evaluation = evaluation_agent.evaluate(current_question, user_answer)

    # 3. Record the result in the manager
    manager.record_answer(user_answer, evaluation)

    # 4. Decide what to return next
    response = {"evaluation": evaluation}
    if manager.is_finished():
        # Use the ReportAgent to generate the final report
        final_report = report_agent.generate(manager.history, getattr(manager, "candidate_details", {}))
        response["final_report"] = final_report
    else:
        next_question = manager.get_current_question()
        response["next_question"] = next_question["question"]

    return response


@app.get("/")
def read_root():
    return {"message": "Excel Interviewer API is running."}


# --- Debug endpoint (temporary, helpful on Render) ---
@app.get("/debug")
def debug():
    return {
        "cwd": str(Path.cwd()),
        "expected_data_file": str(DATA_FILE),
        "exists": DATA_FILE.exists(),
        "questions_loaded_count": len(QUESTIONS) if isinstance(QUESTIONS, list) else 0,
    }
