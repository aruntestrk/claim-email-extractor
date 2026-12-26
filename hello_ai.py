from dotenv import load_dotenv
from openai import OpenAI


def main():
    load_dotenv()
    client = OpenAI()  

    response = client.chat.completions.create(
        model="gpt-6-luna",
        messages=[{"role":"user", "content":"Give me a latest comedy fun fact from Tamil movies"}]
       
    )

    print(response.choices[0].message.content)
    print(f"Prompt tokens: {response.usage.prompt_tokens}")
    print(f"Completion tokens: {response.usage.completion_tokens}")
    print(f"Total tokens: {response.usage.total_tokens}")


if __name__ == "__main__":
    main()