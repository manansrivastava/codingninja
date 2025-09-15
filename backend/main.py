from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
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

# --- Instantiate Agents ---
# These can be created once and reused
question_agent = QuestionAgent()
evaluation_agent = EvaluationAgent()
report_agent = ReportAgent()

# A dictionary to store active InterviewManager instances
interview_sessions = {}


@app.post("/start")
async def start_interview(request: StartRequest):
    """Starts a new interview session using the QuestionAgent."""
    questions = question_agent.get_interview_questions()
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
        final_report = report_agent.generate(manager.history, manager.candidate_details)
        response["final_report"] = final_report
    else:
        next_question = manager.get_current_question()
        response["next_question"] = next_question["question"]

    return response


@app.get("/")
def read_root():
    return {"message": "Excel Interviewer API is running."}