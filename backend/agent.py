import os
import json
import openai
import random
from typing import List, Dict, Any
from dotenv import load_dotenv

load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")


# --- Agent 1: The Question Expert ---
class QuestionAgent:
    """Handles loading and selecting questions from the question bank."""

    def __init__(self, filename="question_bank.json"):
        try:
            with open(filename, "r") as f:
                self.full_bank = json.load(f)
        except FileNotFoundError:
            print(f"FATAL ERROR: {filename} not found. Using fallback questions.")
            self.full_bank = [{"question": "What is VLOOKUP?", "ideal_answer": "It's for vertical lookups."}]

    def get_interview_questions(self, num_questions: int = 5) -> List[Dict]:
        """Gets a random, unique subset of questions for an interview."""
        if num_questions > len(self.full_bank):
            num_questions = len(self.full_bank)
        return random.sample(self.full_bank, num_questions)


# --- Agent 2: The Evaluation Expert ---
class EvaluationAgent:
    """Evaluates a single user answer against an ideal answer."""

    def _get_system_prompt(self, question: str, ideal_answer: str) -> str:
        return f"""
        You are an expert Excel Interviewer. Your task is to evaluate a candidate's answer.
        The question asked was: "{question}"
        The ideal answer or key concepts are: "{ideal_answer}"
        Analyze the user's answer. Provide brief, constructive feedback and score it from 1 to 5.
        Return your evaluation ONLY in the format: "Feedback: [Your feedback]||Score: [Your score]"
        """

    def evaluate(self, question: Dict, user_answer: str) -> Dict:
        """Calls the OpenAI API to get feedback and a score."""
        system_prompt = self._get_system_prompt(question["question"], question["ideal_answer"])
        try:
            response = openai.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_answer}
                ]
            )
            evaluation_text = response.choices[0].message.content
            parts = evaluation_text.split("||")
            return {
                "feedback": parts[0].replace("Feedback:", "").strip(),
                "score": int(parts[1].replace("Score:", "").strip()),
            }
        except Exception as e:
            print(f"Could not evaluate answer: {e}")
            return {"error": "Could not evaluate answer.", "feedback": "AI evaluation failed.", "score": 0}


# --- Agent 3: The Report Expert ---
class ReportAgent:
    """Generates the final interview report."""

    def generate(self, interview_history: List[Dict], candidate_details: Dict) -> str:
        report = f"--- Final Performance Report ---\n"
        report += f"Name: {candidate_details['name']}\nID: {candidate_details['id']}\n\n"
        total_score, max_score = 0, 0

        for record in interview_history:
            report += f"Q: {record['question']}\nYour Answer: {record['user_answer']}\n"
            eval_res = record["evaluation"]
            report += f"Feedback: {eval_res['feedback']} (Score: {eval_res['score']}/5)\n\n"
            if "error" not in eval_res:
                total_score += eval_res['score']
            max_score += 5

        if max_score > 0:
            percentage = (total_score / max_score) * 100
            report += f"Overall Score: {total_score}/{max_score} ({percentage:.1f}%)\n"
        report += "Thank you for completing the interview!"
        return report


# --- The Orchestrator: Manages the interview state ---
class InterviewManager:
    """Manages the state and flow of a single interview session."""

    def __init__(self, candidate_name: str, candidate_id: str, questions: List[Dict]):
        self.candidate_details = {"name": candidate_name, "id": candidate_id}
        self.questions = questions
        self.history: List[Dict[str, Any]] = []
        self.current_question_index = 0
        self.state = "IN_PROGRESS"

    def get_current_question(self) -> Dict:
        """Returns the current question object."""
        return self.questions[self.current_question_index]

    def record_answer(self, user_answer: str, evaluation: Dict):
        """Records the result of one question-answer cycle."""
        current_q = self.get_current_question()
        self.history.append({
            "question": current_q["question"],
            "ideal_answer": current_q["ideal_answer"],
            "user_answer": user_answer,
            "evaluation": evaluation
        })
        self.current_question_index += 1
        if self.current_question_index >= len(self.questions):
            self.state = "FINISHED"

    def is_finished(self) -> bool:
        """Checks if the interview is over."""
        return self.state == "FINISHED"