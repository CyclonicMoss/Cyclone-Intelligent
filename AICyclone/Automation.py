from AppOpener import close, open as appopen
from webbrowser import open as webopen
from pywhatkit import search, playonyt
from dotenv import dotenv_values
from bs4 import BeautifulSoup
from rich import print
import webbrowser
import subprocess
import requests
import keyboard
import asyncio
import time
import os
import pyautogui  # New: For GUI automation
# import File  # Removed because module 'File' could not be resolved

env_vars = dotenv_values(".env")
# Groq handled lazily inside functions

classes = ["zCubwf"]

useragent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.4896.75 Safari/537.36'

professional_response = """*** Provide Answers In a Professional Way, make sure to add full stops, commas, question marks, and use proper grammar. ***
*** Just answer the question from the provided data in a professional way. ***"""

# Global messages list (if needed across calls; otherwise, could be local)
messages = []

def GoogleSearch(Topic):
    search(Topic)
    return f"Performed Google search for '{Topic}'."

def Content(Topic):
    Topic = Topic.replace("content ", "")

    def OpenNotepad(file_path):
        # Removed: No longer opening Notepad since we return content to chat
        pass

    def ContentWriterAI(promt):
        try:
            from groq import Groq
            env_vars_local = dotenv_values(".env")
            GroqAPIKey = env_vars_local.get("GroqAPIKey")
            if not GroqAPIKey:
                return f"Sorry, Groq API key is not configured in .env. Cannot generate content for '{promt}'."
            
            # Local messages and system prompt to avoid global pollution
            local_messages = messages.copy()  # Copy if global state is desired
            SystemChatBot = [{"role": "system", "content" : f"Hello, I am {os.environ.get('USERNAME', 'User')}, You are a very accurate and advanced AI chatbot named Cyclone-Intelligence which also has real-time up-to-date information from the internet.\n{professional_response}"}]
            
            local_messages.append({"role": "user", "content": f"{promt}"})

            client = Groq(api_key=GroqAPIKey)
            completion = client.chat.completions.create(
                model = 'llama-3.3-70b-versatile',
                messages= SystemChatBot + local_messages,
                temperature=0.7,
                max_tokens=2048,
                top_p=1,
                stream=False,
                stop=None
            )

            Answer = completion.choices[0].message.content
            Answer = Answer.replace("</s> ", "")
            messages.append({"role": "assistant", "content": Answer})  # Update global if desired
            return Answer
        except ImportError:
            return "Groq library not available. Install with 'pip install groq' to enable AI content generation."
        except Exception as e:
            return f"Error generating content: {str(e)}. Please check your Groq API key and try again."
        
    Topic = Topic.replace("content ", "")  # Redundant but kept for consistency
    contentByAI = ContentWriterAI(f"Write a detailed article on {Topic} in a professional way.")
    
    # Removed file saving and Notepad opening -- return content directly for chat display
    return f"Generated content for '{Topic}':\n\n{contentByAI}"

def YoutubeSearch(Topic):
    Url4Search = f"https://www.youtube.com/results?search_query={Topic}"
    webbrowser.open(Url4Search)
    return f"Opened YouTube search for '{Topic}'."

def PlayYoutube(query):
    playonyt(query)
    return f"Playing YouTube video for '{query}'."

def OpenApplication(app, sess = requests.Session()):
    try:
        appopen(app, match_closest=True, output=True, throw_error=True)
        return f"Opened application: {app}"
    except Exception as e:
        def extract_links(html):
            if html is None:
                return []
            soup = BeautifulSoup(html, 'html.parser')
            links = soup.find_all('a', {'jsname': 'UWckNb'})
            return [link.get('href') for link in links]
        
        def search_google(query):
            url = f"https://www.google.com/search?q={query}"
            headers = {'User-Agent': useragent}
            response = sess.get(url, headers=headers)

            if response.status_code == 200:
                return response.text
            else:
                print(f"[red]Error: Unable to fetch search results. Status code: {response.status_code}[/red]")
                return None
            
        html = search_google(f"how to open {app} application")

        if html:
            link = extract_links(html)[0] if extract_links(html) else None
            if link:
                webopen(link)
                return f"Searched and opened guide for '{app}'."
            return f"Failed to open '{app}' via search."
        return f"Failed to open '{app}': {str(e)}"
        
def CloseApplication(app):
    if 'chrome' in app:
        pass  # Special handling if needed
    else:
        try:
            close(app, match_closest=True, output=True, throw_error=True)
            return f"Closed application: {app}"
        except:
            return f"Failed to close '{app}'."
        
def set_timer(minutes):
    """Set a timer for specified minutes using Windows Clock app"""
    try:
        pyautogui.FAILSAFE = True  # Move mouse to corner to abort
        # Open Clock app to Timer tab
        subprocess.Popen(['start', 'ms-clock:timer'], shell=True)
        time.sleep(3)  # Wait for app to open (adjust if needed)
        
        # Get screen size for approximate positioning (brittle - adjust for your resolution)
        screen_width, screen_height = pyautogui.size()
        # Click approximate position for minutes input (center-right for standard layout)
        pyautogui.click(screen_width * 0.7, screen_height * 0.4)
        time.sleep(1)
        
        # Clear and type minutes
        pyautogui.hotkey('ctrl', 'a')  # Select all
        pyautogui.typewrite(str(int(minutes)))
        time.sleep(0.5)
        
        # Tab to start button or press Enter (adjust based on layout)
        pyautogui.press('tab')
        pyautogui.press('enter')  # Starts the timer
        
        return f"Timer set for {minutes} minutes in Clock app."
    except Exception as e:
        return f"Failed to set timer: {str(e)}. Please set it manually in Clock app."

def set_alarm(alarm_time):
    """Set an alarm at specified time (HH:MM) using Windows Clock app"""
    try:
        pyautogui.FAILSAFE = True
        # Open Clock app to Alarm tab
        subprocess.Popen(['start', 'ms-clock:alarm'], shell=True)
        time.sleep(3)  # Wait for app to open
        
        # Click approximate position for + Add button (top-right)
        screen_width, screen_height = pyautogui.size()
        pyautogui.click(screen_width * 0.9, screen_height * 0.1)
        time.sleep(2)
        
        # Type the time (assumes HH:MM format)
        pyautogui.typewrite(alarm_time)
        time.sleep(0.5)
        
        # Save (Enter or click Save - approximate)
        pyautogui.press('enter')
        
        return f"Alarm set for {alarm_time} in Clock app."
    except Exception as e:
        return f"Failed to set alarm: {str(e)}. Please set it manually in Clock app."

def System(command):
    # Existing functions...
    def mute():
        keyboard.press('volume mute')
        keyboard.release('volume mute')
        return "Muted audio."

    def unmute():
        keyboard.press('volume mute')
        keyboard.release('volume mute')
        return "Unmuted audio."
    
    def volumeup():
        for _ in range(5):
            keyboard.press('volume up')
            keyboard.release('volume up')
        return "Increased volume."
    
    def volumedown():
        for _ in range(5):
            keyboard.press('volume down')
            keyboard.release('volume down')
        return "Decreased volume."
    
    def screenshot():
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab()
            timestamp = time.strftime("%Y%m%d-%H%M%S")
            os.makedirs("Data/Screenshots", exist_ok=True)
            screenshot.save(rf"Data\Screenshots\screenshot_{timestamp}.png")
            return "Screenshot saved to Data/Screenshots/"
        except ImportError:
            print("[red]PIL module not found. Please install it using 'pip install Pillow'[/red]")
            return "Screenshot failed: PIL not installed."
        except Exception as e:
            print(f"[red]Error taking screenshot: {e}[/red]")
            return f"Screenshot failed: {str(e)}"

    # New: Alarm/Timer commands
    if command.startswith("set_timer "):
        try:
            minutes = float(command.split("set_timer ")[1])
            return set_timer(minutes)
        except:
            return "Invalid timer format. Use: set_timer <minutes>"
    
    if command.startswith("set_alarm "):
        try:
            alarm_time = command.split("set_alarm ")[1]
            return set_alarm(alarm_time)
        except:
            return "Invalid alarm format. Use: set_alarm HH:MM"
    
    # Existing system commands...
    if command == "mute":
        return mute()
    
    elif command == "unmute":
        return unmute()
    
    elif command == "volume up":
        return volumeup()

    elif command == "volume down":
        return volumedown()
    
    elif command == "screenshot":
        return screenshot()

    return f"System command '{command}' executed."

async def TranslateAndExecute(commands: list[str]):
    results = []
    
    for command in commands:
        if command.startswith("open "):
            if "open it" in command:
                pass
            if "open file" == command:
                pass
            else:
                result = await asyncio.to_thread(OpenApplication, command.removeprefix("open "))
                results.append(result)

        elif command.startswith("general "):
            pass
        elif command.startswith("realtime "):
            pass
        elif command.startswith("close "):
            result = await asyncio.to_thread(CloseApplication, command.removeprefix("close "))
            results.append(result)

        elif command.startswith("play "):
            result = await asyncio.to_thread(PlayYoutube, command.removeprefix("play "))
            results.append(result)

        elif command.startswith("content "):
            result = await asyncio.to_thread(Content, command.removeprefix("content "))
            results.append(result)
    
        elif command.startswith("google Search "):
            result = await asyncio.to_thread(GoogleSearch, command.removeprefix("google Search "))
            results.append(result)

        elif command.startswith("youtube Search "):
            result = await asyncio.to_thread(YoutubeSearch, command.removeprefix("youtube Search "))
            results.append(result)

        elif command.startswith("system "):
            result = await asyncio.to_thread(System, command.removeprefix("system "))
            results.append(result)

        else:
            print(f"[red]Unknown command: {command}[/red]")
            results.append(f"Unknown command: {command}")

    return results  # Return list of results

async def Automation(commands: list[str]):
    results = await TranslateAndExecute(commands)
    return results  # Now returns the list for the caller to use

if __name__ == "__main__":
    # Test: Run and print results
    results = asyncio.run(Automation(["system set_timer 1"]))
    print("Test Results:", results)