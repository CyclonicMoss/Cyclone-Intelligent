from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from dotenv import dotenv_values
import os
import time
import mtranslate as mt
from selenium.common.exceptions import NoSuchElementException
import logging

# Add language code mapping
LANGUAGE_CODES = {
    "malayalam": "ml-IN",
    "english": "en-US",
    # Add more languages as needed
}

env_vars = dotenv_values(".env")
inputLanguage = env_vars.get("InputLanguage", "en")
# Convert language name to proper code
language_code = LANGUAGE_CODES.get(inputLanguage.lower(), "en-US")

HtmlCode = '''<!DOCTYPE html>
<html lang="en">
<head>
    <title>Speech Recognition</title>
</head>
<body>
    <button id="start" onclick="startRecognition()">Start Recognition</button>
    <button id="end" onclick="stopRecognition()">Stop Recognition</button>
    <p id="output"></p>
    <script>
        const output = document.getElementById('output');
        let recognition;

        function startRecognition() {
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            recognition = new SpeechRecognition();
            recognition.lang = '__INPUT_LANGUAGE__';
            recognition.continuous = true;

            recognition.onresult = function(event) {
                const transcript = event.results[event.results.length - 1][0].transcript;
                output.textContent += transcript;
            };

            recognition.onend = function() {
                recognition.start();
            };
            recognition.start();
        }

        function stopRecognition() {
            if (recognition) {
                recognition.stop();
            }
            output.innerHTML = "";
        }
    </script>
</body>
</html>'''


HtmlCode = HtmlCode.replace("__INPUT_LANGUAGE__", language_code)

os.makedirs("Data", exist_ok=True)
with open(r"Data/Voice.html", "w", encoding="utf-8") as f:
    f.write(HtmlCode)

current_dir = os.getcwd()

Link = f"{current_dir}/Data/Voice.html"

chrome_options = Options()
user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/89.0.142.86 Safari/537.36"
chrome_options.add_argument(f"user-agent={user_agent}")
chrome_options.add_argument("--use-fake-ui-for-media-stream")
chrome_options.add_argument("--headless=new")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--remote-allow-origins=*")
chrome_options.add_argument("--log-level=3")  
chrome_options.add_argument("--silent")
chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
chrome_options.add_experimental_option('useAutomationExtension', False)


logging.getLogger('selenium').setLevel(logging.ERROR)
logging.getLogger('urllib3').setLevel(logging.ERROR)

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

TempDirPath = rf"{current_dir}\Frontend\Files"
os.makedirs(TempDirPath, exist_ok=True)  

def SetAssistantStatus(status):
    with open(rf"{TempDirPath}\Statues.data", "w", encoding="utf-8") as file:
        file.write(status)

def QueryModifier(Query):
    new_quary = Query.lower().strip()
    if not new_quary:
        return ""
    query_words = new_quary.split()
    question_words = ["what", "when", "where", "which", "who", "whom", "whose", "why", "how"]


    last_word = query_words[-1] if query_words else ""
    last_char = last_word[-1] if last_word else ""

    if any(new_quary.startswith(qw + " ") or new_quary == qw for qw in question_words):
        if last_char in ['.', '?', '!', ',']:
            new_quary = new_quary[:-1] + "?"
        else:
            new_quary += "?"
    else:
        if last_char in ['.', '?', '!', ',']:
            new_quary = new_quary[:-1] + "."
        else:
            new_quary += "."

    return new_quary.capitalize()

def UniversalTranslator(Text):
    english_translation = mt.translate(Text, "en", "auto")
    return english_translation.capitalize()

def SpeechRecognition(timeout_seconds: int = 20):
    driver.get("file:///" + Link)
    try:
        driver.find_element(by=By.ID, value="start").click()
    except NoSuchElementException:
        return ""

    start_time = time.time()
    input_lang = (inputLanguage or "en").lower()

    while True:
        
        if time.time() - start_time > timeout_seconds:
            try:
                driver.find_element(by=By.ID, value="end").click()
            except Exception:
                pass
            return ""

        try:
            Text = driver.find_element(by=By.ID, value="output").text

            if Text and Text.strip():
                
                try:
                    driver.find_element(by=By.ID, value="end").click()
                except Exception:
                    pass

                if "en" in input_lang:
                    return QueryModifier(Text)
                else:
                    SetAssistantStatus("Translating....")
                    return QueryModifier(UniversalTranslator(Text))

        except Exception:
            # brief sleep to avoid busy loop
            time.sleep(0.2)
            continue

if __name__ == "__main__":
    while True:
        Text = SpeechRecognition()
        if Text:
            print(Text)
        else:
            # no text recognized; small sleep to avoid tight loop
            time.sleep(0.5)
