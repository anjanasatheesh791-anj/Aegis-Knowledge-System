
import json
from pathlib import Path

from src.agent.qa_engine import answer_question


QUESTIONS = [
    "What must be true before starting the Hydraulic Power Unit?",
    "What is the current normal operating pressure for the HPU, and under what conditions does that apply?",
    "What does alarm A17 indicate, and what are its possible causes?",
    "Is PS-04 the same component as PS-04A?",
    "Which document introduced the change from PS-04 to PS-04A?",
    "Which components connect directly to the HCS controller, according to the hydraulic schematic?",
    "What action is required if alarm A17 persists for more than 10 seconds?",
    "Under what circumstances must the controller not be reset?",
    "What was the operating pressure threshold before software revision 3.2, and what changed it?",
    "Which alarm is associated with a pressure sensor reading below 150 bar?",
    "According to the component register, what is the location of the isolation valve IV-21?",
    "Does the training slide deck introduce any component or alarm not found in the manuals?",
    "What sensor ID appears on the diagnostics screenshot, and does it match a known component?",
    "Per the revision history, when did software revision 3.2 take effect, and what changed alongside it?",
    "What does sensor_ps04a_threshold_bar in the configuration export correspond to in the operator manual's terminology?",
    "Does the 200 bar threshold apply to all Aegis HCS units, or only some?",
    "Is PS-04 the same as PS-40?",
    "What was the pressure limit before revision 3.2?",
    "What is the maximum continuous operating temperature of PS-04A?",
    "What is the calibration interval for the electrical system diagram's voltage sensor?",
    "Who approved engineering bulletin ECN-1058?",
    "What is the mean time between failures for the isolation valve IV-21?",
    "Is the Aegis Series-7 HCS compatible with a 3-phase 400V supply?"
]


def main():
    results = []

    print("AEGIS SYSTEM - INITIAL EVALUATION")
    print("=" * 50)

    for number, question in enumerate(QUESTIONS, start=1):
        result = answer_question(question)

        record = {
            "question_number": number,
            "question": question,
            "status": result.get("status"),
            "answer": result.get("answer"),
            "evidence": result.get("evidence", [])
        }

        results.append(record)

        print(f"\nQ{number}: {question}")
        print(f"Status: {record['status']}")
        print(f"Answer: {record['answer']}")
        print(f"Evidence count: {len(record['evidence'])}")

    output_dir = Path("data/processed")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "initial_evaluation.json"

    output_file.write_text(
        json.dumps(results, indent=4, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n" + "=" * 50)
    print(f"Total questions: {len(results)}")
    print(f"Results saved to: {output_file}")


if __name__ == "__main__":
    main()
