from http.server import BaseHTTPRequestHandler, HTTPServer

from openai import APIError, OpenAI

from config.config import OPENROUTER_API_KEY, OPENROUTER_BASE_URL

client = OpenAI(
    base_url=OPENROUTER_BASE_URL,
    api_key=OPENROUTER_API_KEY,
    timeout=20,
)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        question = input("Введите вопрос: ")
        try:
            response = client.chat.completions.create(
                model="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
                messages=[
                    {"role": "system", "content": "ты карманный ии помошьник, твоё дело отвечать быстро четко и ОЧЕНЬ ОЧЕНЬ  КРАТКО так как маленький дисплэй и твой ответ не помещается полностью"},
                    {"role": "user", "content": question}
                ],
            )
            answer = response.choices[0].message.content
            if not answer:
                self.send_error(502, "Empty response")
                return

            data = answer.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            print("Ответ:", answer)
        except APIError as error:
            print("Ошибка OpenRouter:", error)
            self.send_error(502, "OpenRouter error")


print("Сервер запущен")
HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()