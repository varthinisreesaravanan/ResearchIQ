
from pathlib import Path
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_FOLDER / ".env")


def generate_answer(prompt):

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite"
    )

    response = llm.invoke(prompt)

    if isinstance(response.content, str):
        return response.content

    answer = "\n".join(
        block["text"]
        for block in response.content
        if isinstance(block, dict) and "text" in block
    )

    return answer


if __name__ == "__main__":

    test_prompt = "Explain Retrieval Augmented Generation in simple words."

    answer = generate_answer(test_prompt)

    print("\nGemini Answer:\n")
    print(answer)
