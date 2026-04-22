import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import speech_recognition as sr
import pyttsx3
import webbrowser
import datetime
import requests
import time
import os
import subprocess
import threading
import pyautogui
import pywhatkit
import re
import random
import urllib.parse
import pygame

# For rotating image
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


# =========================================================
# CONFIG
# =========================================================
ASSISTANT_NAME = "JARVIS AI"
WINDOW_TITLE = "Automated AI Assistant"
WINDOW_SIZE = "1280x760"

# Save your robot/AI image with this name in same folder
IMAGE_PATH = "ai_bg.jpg"

CLAUDE_API_KEY = "YOUR_CLAUDE_API_KEY"
OPENWEATHER_API_KEY = "YOUR_OPENWEATHER_API_KEY"
NEWS_API_KEY = "YOUR_NEWSAPI_KEY"


# =========================================================
# TEXT TO SPEECH ENGINE
# =========================================================
engine = pyttsx3.init()
engine.setProperty("rate", 170)
engine.setProperty("volume", 1.0)

voices = engine.getProperty("voices")
if voices:
    try:
        engine.setProperty("voice", voices[0].id)
    except Exception:
        pass


# =========================================================
# MAIN GUI CLASS
# =========================================================
class AIAssistantGUI:
    def __init__(self, root):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.configure(bg="#050816")
        self.root.minsize(1100, 680)

        self.is_listening = False
        self.stop_requested = False
        self.status_var = tk.StringVar(value="System Ready")
        self.time_var = tk.StringVar(value="--:--:--")
        self.command_var = tk.StringVar()

        # rotating image variables
        self.original_ai_image = None
        self.rotated_tk_image = None
        self.rotation_angle = 0

        # music player variables
        self.music_folder = os.path.join(os.path.expanduser("~"), "Music")
        self.playlist = []
        self.current_song_index = 0
        self.is_paused = False
        self.music_ready = False

        self._init_music_player()
        self._build_ui()
        self._update_clock()
        self._animate_status_glow()
        self._load_ai_image()
        self._rotate_ai_image()

        self.speak(
            f"Hello! I am {ASSISTANT_NAME}. Your automated AI assistant is ready."
        )

    # =====================================================
    # MUSIC PLAYER INIT
    # =====================================================
    def _init_music_player(self):
        try:
            pygame.mixer.init()
            self.music_ready = True

            os.makedirs(self.music_folder, exist_ok=True)
            self.refresh_playlist()
        except Exception:
            self.music_ready = False

    def refresh_playlist(self):
        try:
            if not os.path.exists(self.music_folder):
                os.makedirs(self.music_folder, exist_ok=True)

            self.playlist = [
                f for f in os.listdir(self.music_folder)
                if f.lower().endswith((".mp3", ".wav", ".ogg"))
            ]
            self.playlist.sort()
        except Exception:
            self.playlist = []

    # =====================================================
    # UI
    # =====================================================
    def _build_ui(self):
        # Header
        self.header_frame = tk.Frame(self.root, bg="#071225", bd=0)
        self.header_frame.pack(fill="x", padx=20, pady=(15, 10))

        tk.Label(
            self.header_frame,
            text="AUTOMATED AI ASSISTANT",
            font=("Orbitron", 24, "bold"),
            fg="#7df9ff",
            bg="#071225"
        ).pack(side="left", padx=20, pady=15)

        self.clock_label = tk.Label(
            self.header_frame,
            textvariable=self.time_var,
            font=("Consolas", 20, "bold"),
            fg="#7df9ff",
            bg="#071225"
        )
        self.clock_label.pack(side="right", padx=20)

        # Main frame
        self.main_frame = tk.Frame(self.root, bg="#050816")
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=10)

        # LEFT PANEL
        self.left_panel = tk.Frame(self.main_frame, bg="#0a1630", width=360)
        self.left_panel.pack(side="left", fill="y", padx=(0, 15))
        self.left_panel.pack_propagate(False)

        tk.Label(
            self.left_panel,
            text="CONTROL PANEL",
            font=("Orbitron", 17, "bold"),
            fg="#7df9ff",
            bg="#0a1630"
        ).pack(pady=(20, 8))

        self.status_label = tk.Label(
            self.left_panel,
            textvariable=self.status_var,
            font=("Segoe UI", 13, "bold"),
            fg="#00ffcc",
            bg="#0a1630"
        )
        self.status_label.pack(pady=(0, 15))

        # Rotating AI image canvas
        self.ai_canvas = tk.Canvas(
            self.left_panel,
            width=260,
            height=260,
            bg="#0a1630",
            highlightthickness=0,
            bd=0
        )
        self.ai_canvas.pack(pady=10)
        self.ai_canvas.create_oval(15, 15, 245, 245, outline="#00eaff", width=3)
        self.ai_canvas.create_oval(25, 25, 235, 235, outline="#123f68", width=2)
        self.ai_image_item = self.ai_canvas.create_text(
            130, 130,
            text="AI",
            fill="#7df9ff",
            font=("Orbitron", 34, "bold")
        )

        self.listen_button = tk.Button(
            self.left_panel,
            text="🎤 Start Listening",
            font=("Segoe UI", 13, "bold"),
            bg="#00c8ff",
            fg="black",
            activebackground="#7df9ff",
            activeforeground="black",
            width=22,
            height=2,
            bd=0,
            cursor="hand2",
            command=self.start_listening_thread
        )
        self.listen_button.pack(pady=10)

        self.stop_button = tk.Button(
            self.left_panel,
            text="⏹ Stop Assistant",
            font=("Segoe UI", 13, "bold"),
            bg="#ff4d6d",
            fg="white",
            activebackground="#ff7b93",
            activeforeground="white",
            width=22,
            height=2,
            bd=0,
            cursor="hand2",
            command=self.stop_assistant
        )
        self.stop_button.pack(pady=8)

        self.command_entry = ttk.Entry(
            self.left_panel,
            textvariable=self.command_var,
            font=("Segoe UI", 12),
            width=28
        )
        self.command_entry.pack(pady=(16, 8), ipady=6)
        self.command_entry.bind("<Return>", self.handle_manual_command)

        self.send_button = tk.Button(
            self.left_panel,
            text="Send Manual Command",
            font=("Segoe UI", 11, "bold"),
            bg="#7df9ff",
            fg="black",
            width=22,
            bd=0,
            cursor="hand2",
            command=self.handle_manual_command
        )
        self.send_button.pack(pady=(0, 15))

        tk.Label(
            self.left_panel,
            text="Quick Actions",
            font=("Segoe UI", 14, "bold"),
            fg="#7df9ff",
            bg="#0a1630"
        ).pack(pady=(8, 10))

        quick_frame = tk.Frame(self.left_panel, bg="#0a1630")
        quick_frame.pack()

        quick_buttons = [
            ("Time", lambda: self.process_command("time")),
            ("Date", lambda: self.process_command("date")),
            ("Weather", lambda: self.process_command("weather in Hyderabad")),
            ("News", lambda: self.process_command("news")),
            ("YouTube", lambda: self.process_command("open youtube")),
            ("Music", lambda: self.process_command("play music")),
            ("Google", lambda: self.process_command("open google")),
            ("Screenshot", lambda: self.process_command("screenshot")),
            ("Joke", lambda: self.process_command("joke")),
        ]

        for i, (text, cmd) in enumerate(quick_buttons):
            btn = tk.Button(
                quick_frame,
                text=text,
                command=cmd,
                font=("Segoe UI", 10, "bold"),
                bg="#10264d",
                fg="white",
                activebackground="#1d3d75",
                activeforeground="white",
                width=12,
                bd=0,
                cursor="hand2"
            )
            btn.grid(row=i // 2, column=i % 2, padx=6, pady=6, ipadx=4, ipady=7)

        # RIGHT PANEL
        self.right_panel = tk.Frame(self.main_frame, bg="#071225")
        self.right_panel.pack(side="right", fill="both", expand=True)

        tk.Label(
            self.right_panel,
            text="AI CONSOLE",
            font=("Orbitron", 18, "bold"),
            fg="#7df9ff",
            bg="#071225"
        ).pack(pady=(18, 10))

        tk.Label(
            self.right_panel,
            text="Your Command",
            font=("Segoe UI", 13, "bold"),
            fg="#c9f7ff",
            bg="#071225"
        ).pack(anchor="w", padx=24)

        self.user_text = scrolledtext.ScrolledText(
            self.right_panel,
            height=7,
            font=("Consolas", 12),
            bg="#091831",
            fg="#9cecff",
            insertbackground="white",
            bd=0,
            wrap="word"
        )
        self.user_text.pack(fill="x", padx=24, pady=(6, 18))

        tk.Label(
            self.right_panel,
            text="Assistant Response",
            font=("Segoe UI", 13, "bold"),
            fg="#c9f7ff",
            bg="#071225"
        ).pack(anchor="w", padx=24)

        self.response_text = scrolledtext.ScrolledText(
            self.right_panel,
            height=16,
            font=("Consolas", 12),
            bg="#091831",
            fg="#7dffb3",
            insertbackground="white",
            bd=0,
            wrap="word"
        )
        self.response_text.pack(fill="both", expand=True, padx=24, pady=(6, 20))

        self._insert_response("System initialized successfully. Ready to accept commands.\n")
        self._insert_response(f"Offline music folder: {self.music_folder}")
        self._insert_response("Use commands like: play song name, pause music, next song, volume up")

    # =====================================================
    # AI IMAGE LOADING
    # =====================================================
    def _load_ai_image(self):
        if not PIL_AVAILABLE:
            self._insert_response("Pillow is not installed. Rotating AI image disabled.")
            return

        if not os.path.exists(IMAGE_PATH):
            self._insert_response(f"Image not found: {IMAGE_PATH}. Rotating AI image disabled.")
            return

        try:
            img = Image.open(IMAGE_PATH).convert("RGBA")
            img = img.resize((180, 180))
            self.original_ai_image = img
        except Exception as e:
            self._insert_response(f"Could not load AI image: {e}")

    def _rotate_ai_image(self):
        if self.original_ai_image is not None and PIL_AVAILABLE:
            try:
                self.rotation_angle = (self.rotation_angle + 2) % 360
                rotated = self.original_ai_image.rotate(
                    self.rotation_angle,
                    resample=Image.Resampling.BICUBIC,
                    expand=True
                )
                self.rotated_tk_image = ImageTk.PhotoImage(rotated)
                self.ai_canvas.delete("ai_img")
                self.ai_canvas.create_image(
                    130, 130,
                    image=self.rotated_tk_image,
                    tags="ai_img"
                )
            except Exception:
                pass

        self.root.after(50, self._rotate_ai_image)

    # =====================================================
    # CLOCK + STATUS
    # =====================================================
    def _update_clock(self):
        now = datetime.datetime.now().strftime("%I:%M:%S %p")
        self.time_var.set(now)
        self.root.after(1000, self._update_clock)

    def _animate_status_glow(self):
        colors = ["#00ffcc", "#7df9ff", "#94ffea", "#7df9ff"]
        current = getattr(self, "_glow_index", 0)
        self.status_label.config(fg=colors[current])
        self._glow_index = (current + 1) % len(colors)
        self.root.after(450, self._animate_status_glow)

    # =====================================================
    # TEXT HELPERS
    # =====================================================
    def _insert_user(self, text):
        self.user_text.insert("end", text + "\n")
        self.user_text.see("end")

    def _insert_response(self, text):
        self.response_text.insert("end", text + "\n")
        self.response_text.see("end")

    # =====================================================
    # SPEAK
    # =====================================================
    def speak(self, text):
        self.status_var.set("Speaking...")
        self._insert_response(f"{ASSISTANT_NAME}: {text}")
        print(f"{ASSISTANT_NAME}: {text}")
        try:
            engine.say(text)
            engine.runAndWait()
        except Exception:
            pass
        self.status_var.set("Ready")

    # =====================================================
    # LISTENING
    # =====================================================
    def start_listening_thread(self):
        if self.is_listening:
            messagebox.showinfo("Info", "Assistant is already listening.")
            return
        threading.Thread(target=self.listen_and_process, daemon=True).start()

    def listen_and_process(self):
        self.is_listening = True
        self.status_var.set("Listening...")
        recognizer = sr.Recognizer()

        try:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
                self.status_var.set("Recognizing...")
                command = recognizer.recognize_google(audio)
                command = command.lower().strip()
                self._insert_user(command)
                self.process_command(command)
        except sr.WaitTimeoutError:
            self._insert_response("No speech detected.")
            self.status_var.set("Ready")
        except sr.UnknownValueError:
            self._insert_response("Could not understand your voice command.")
            self.status_var.set("Ready")
        except sr.RequestError:
            self._insert_response("Speech recognition service is not available.")
            self.status_var.set("Ready")
        except Exception as e:
            self._insert_response(f"Error: {e}")
            self.status_var.set("Ready")
        finally:
            self.is_listening = False

    def handle_manual_command(self, event=None):
        command = self.command_var.get().strip().lower()
        if not command:
            return
        self._insert_user(command)
        self.command_var.set("")
        threading.Thread(target=self.process_command, args=(command,), daemon=True).start()

    # =====================================================
    # AI API
    # =====================================================
    def ask_ai(self, question):
        if CLAUDE_API_KEY == "YOUR_CLAUDE_API_KEY":
            return "Please add your Claude API key in the code to enable AI answers."

        url = "https://api.anthropic.com/v1/messages"
        headers = {
            "x-api-key": CLAUDE_API_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json"
        }
        data = {
            "model": "claude-sonnet-4-20250514",
            "max_tokens": 220,
            "messages": [
                {
                    "role": "user",
                    "content": f"Answer briefly for a smart voice assistant GUI: {question}"
                }
            ]
        }

        try:
            response = requests.post(url, headers=headers, json=data, timeout=12)
            response.raise_for_status()
            result = response.json()
            return result["content"][0]["text"]
        except Exception:
            return "Sorry, I could not connect to the AI service right now."

    # =====================================================
    # FEATURES
    # =====================================================
    def get_weather(self, city):
        if OPENWEATHER_API_KEY == "YOUR_OPENWEATHER_API_KEY":
            self.speak("Please add your OpenWeather API key in the code.")
            return

        url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={OPENWEATHER_API_KEY}&units=metric"
        try:
            response = requests.get(url, timeout=6)
            data = response.json()
            if str(data.get("cod")) == "200":
                temp = data["main"]["temp"]
                feels = data["main"]["feels_like"]
                desc = data["weather"][0]["description"]
                humidity = data["main"]["humidity"]
                self.speak(
                    f"Weather in {city}: {desc}. Temperature is {temp} degree Celsius, feels like {feels} degree, humidity {humidity} percent."
                )
            else:
                self.speak(f"Could not find weather for {city}.")
        except Exception:
            self.speak("Sorry, I could not fetch the weather right now.")

    def get_news(self):
        if NEWS_API_KEY == "YOUR_NEWSAPI_KEY":
            self.speak("Please add your News API key in the code.")
            return

        url = f"https://newsapi.org/v2/top-headlines?country=in&pageSize=5&apiKey={NEWS_API_KEY}"
        try:
            response = requests.get(url, timeout=6)
            data = response.json()
            articles = data.get("articles", [])
            if articles:
                combined = "Here are the top headlines. " + " ".join(
                    [f"Headline {i + 1}: {a.get('title', 'No title')}." for i, a in enumerate(articles[:5])]
                )
                self.speak(combined)
            else:
                self.speak("No news found right now.")
        except Exception:
            self.speak("Sorry, I could not fetch the news right now.")

    def set_alarm(self, alarm_time_str, message="Time's up"):
        def alarm_thread():
            while not self.stop_requested:
                now = datetime.datetime.now().strftime("%I:%M %p").lower()
                if now == alarm_time_str.lower():
                    self.speak(f"Alarm. {message}")
                    break
                time.sleep(20)

        threading.Thread(target=alarm_thread, daemon=True).start()
        self.speak(f"Alarm set for {alarm_time_str}.")

    def set_reminder(self, minutes, message):
        def reminder_thread():
            time.sleep(minutes * 60)
            if not self.stop_requested:
                self.speak(f"Reminder: {message}")

        threading.Thread(target=reminder_thread, daemon=True).start()
        self.speak(f"Okay. I will remind you about {message} after {minutes} minutes.")

    def send_whatsapp(self, phone_number, message, hour, minute):
        try:
            self.speak("Sending WhatsApp message. Keep WhatsApp Web open.")
            pywhatkit.sendwhatmsg(phone_number, message, hour, minute, wait_time=15)
            self.speak("WhatsApp message sent successfully.")
        except Exception as e:
            self.speak("Sorry, I could not send the WhatsApp message.")
            self._insert_response(f"WhatsApp Error: {e}")

    def open_app(self, command):
        apps = {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "paint": "mspaint.exe",
            "word": "winword.exe",
            "excel": "excel.exe",
            "powerpoint": "powerpnt.exe",
            "file explorer": "explorer.exe",
            "task manager": "taskmgr.exe",
            "camera": "start microsoft.windows.camera:",
            "settings": "start ms-settings:",
            "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "vs code": r"C:\Users\dunga\AppData\Local\Programs\Microsoft VS Code\Code.exe",
            "spotify": r"C:\Users\dunga\AppData\Roaming\Spotify\Spotify.exe",
            "vlc": r"C:\Program Files\VideoLAN\VLC\vlc.exe",
        }

        for app_name, app_path in apps.items():
            if app_name in command:
                try:
                    self.speak(f"Opening {app_name}")
                    if app_path.startswith("start "):
                        os.system(app_path)
                    else:
                        subprocess.Popen(app_path)
                    return
                except Exception as e:
                    self.speak(f"Sorry, I could not open {app_name}.")
                    self._insert_response(f"Open App Error: {e}")
                    return

        self.speak("Sorry, I don't know that app.")

    def take_screenshot(self):
        try:
            folder = os.path.join(os.path.expanduser("~"), "Pictures")
            os.makedirs(folder, exist_ok=True)
            filename = os.path.join(
                folder,
                f"screenshot_{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.png"
            )
            screenshot = pyautogui.screenshot()
            screenshot.save(filename)
            self.speak("Screenshot taken and saved to your Pictures folder.")
            self._insert_response(f"Saved screenshot: {filename}")
        except Exception as e:
            self.speak("Sorry, I could not take the screenshot.")
            self._insert_response(f"Screenshot Error: {e}")

    # =====================================================
    # MUSIC PLAYER FUNCTIONS
    # =====================================================
    def play_music(self, song_name=None):
        if not self.music_ready:
            self.speak("Music player is not ready. Please install pygame properly.")
            return

        self.refresh_playlist()

        if not self.playlist:
            self.speak("No songs found in your Music folder.")
            self._insert_response(f"Please add MP3 files to: {self.music_folder}")
            return

        try:
            selected_index = None

            if song_name:
                cleaned_song = song_name.lower().strip()
                for i, song in enumerate(self.playlist):
                    if cleaned_song in song.lower():
                        selected_index = i
                        break

            if selected_index is not None:
                self.current_song_index = selected_index

            song_path = os.path.join(self.music_folder, self.playlist[self.current_song_index])

            pygame.mixer.music.load(song_path)
            pygame.mixer.music.play()
            pygame.mixer.music.set_volume(0.7)

            self.is_paused = False
            self.speak(f"Playing {self.playlist[self.current_song_index]}")
            self._insert_response(f"Now playing: {song_path}")

        except Exception as e:
            self.speak("Sorry, I could not play the song.")
            self._insert_response(f"Music Error: {e}")

    def pause_music(self):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        try:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.speak("Music paused")
        except Exception as e:
            self._insert_response(f"Pause Music Error: {e}")

    def resume_music(self):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        try:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.speak("Music resumed")
        except Exception as e:
            self._insert_response(f"Resume Music Error: {e}")

    def next_song(self):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        self.refresh_playlist()

        if not self.playlist:
            self.speak("No songs found in your Music folder.")
            return

        self.current_song_index = (self.current_song_index + 1) % len(self.playlist)
        self.play_music()

    def previous_song(self):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        self.refresh_playlist()

        if not self.playlist:
            self.speak("No songs found in your Music folder.")
            return

        self.current_song_index = (self.current_song_index - 1) % len(self.playlist)
        self.play_music()

    def stop_music(self):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        try:
            pygame.mixer.music.stop()
            self.is_paused = False
            self.speak("Music stopped")
        except Exception as e:
            self._insert_response(f"Stop Music Error: {e}")

    def mute_music(self):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        try:
            pygame.mixer.music.set_volume(0.0)
            self.speak("Muted")
        except Exception as e:
            self._insert_response(f"Mute Music Error: {e}")

    def set_volume(self, change):
        if not self.music_ready:
            self.speak("Music player is not ready.")
            return

        try:
            current_volume = pygame.mixer.music.get_volume()
            new_volume = max(0.0, min(1.0, current_volume + change))
            pygame.mixer.music.set_volume(new_volume)
            self.speak(f"Volume set to {int(new_volume * 100)} percent")
        except Exception as e:
            self._insert_response(f"Volume Error: {e}")

    # =====================================================
    # YOUTUBE HELPERS
    # =====================================================
    def open_youtube_song(self, song):
        try:
            query = urllib.parse.quote(song)
            url = f"https://www.youtube.com/results?search_query={query}"
            self.speak(f"Opening {song} on YouTube. Ads may appear depending on YouTube.")
            webbrowser.open(url)
        except Exception as e:
            self.speak("Sorry, I could not open YouTube for that song.")
            self._insert_response(f"YouTube Error: {e}")

    def play_song_on_youtube(self, song):
        try:
            self.speak(f"Playing {song} on YouTube. Ads may appear depending on YouTube.")
            pywhatkit.playonyt(song)
        except Exception as e:
            self._insert_response(f"pywhatkit play error: {e}")
            self.open_youtube_song(song)

    @staticmethod
    def extract_number(text):
        numbers = re.findall(r"\d+", text)
        return int(numbers[0]) if numbers else None

    # =====================================================
    # COMMAND PROCESSOR
    # =====================================================
    def process_command(self, command):
        if not command:
            return

        try:
            if any(word in command for word in ["hello", "hi", "hey"]):
                hour = datetime.datetime.now().hour
                greet = "Good morning" if hour < 12 else "Good afternoon" if hour < 17 else "Good evening"
                self.speak(f"{greet}. I am {ASSISTANT_NAME}. How can I help you?")

            elif "time" in command:
                self.speak(datetime.datetime.now().strftime("It is %I:%M %p"))

            elif "date" in command or "today" in command:
                self.speak(datetime.datetime.now().strftime("Today is %A, %B %d, %Y"))

            elif "weather" in command:
                city = command.split("in", 1)[-1].strip() if "in" in command else "Hyderabad"
                self.get_weather(city)

            elif "news" in command or "headlines" in command:
                self.get_news()

            elif "set alarm" in command:
                self.speak("Please type the alarm time like 05:30 PM in the command box.")

            elif "remind me" in command or "reminder" in command:
                num = self.extract_number(command)
                if num:
                    self.set_reminder(num, "This is your reminder")
                else:
                    self.speak("Please say something like remind me in 10 minutes.")

            elif "whatsapp" in command and ("send" in command or "message" in command):
                self.speak("Please customize the WhatsApp phone number and message feature if you want full automatic sending.")

            elif "open" in command and any(app in command for app in [
                "notepad", "calculator", "paint", "word", "excel", "powerpoint",
                "file explorer", "task manager", "camera", "settings", "chrome", "vs code", "spotify", "vlc"
            ]):
                self.open_app(command)

            # OFFLINE MUSIC COMMANDS
            elif "play song" in command:
                song = command.replace("play song", "").strip()
                self.play_music(song if song else None)

            elif "play music" in command:
                song = command.replace("play music", "").strip()
                self.play_music(song if song else None)

            elif "pause music" in command or command == "pause":
                self.pause_music()

            elif "resume music" in command or "continue music" in command or command == "resume":
                self.resume_music()

            elif "next song" in command or "next music" in command:
                self.next_song()

            elif "previous song" in command or "previous music" in command or "back song" in command:
                self.previous_song()

            elif "stop music" in command:
                self.stop_music()

            elif "mute" in command:
                self.mute_music()

            elif "volume up" in command:
                self.set_volume(0.2)

            elif "volume down" in command:
                self.set_volume(-0.2)

            # YOUTUBE COMMANDS
            elif "youtube" in command or "song on youtube" in command or "music on youtube" in command:
                if "play" in command:
                    song = command.split("play", 1)[-1].strip()
                    if song:
                        self.play_song_on_youtube(song)
                    else:
                        self.speak("Please say the song name after play.")
                elif "open youtube" in command:
                    self.speak("Opening YouTube")
                    webbrowser.open("https://www.youtube.com")
                else:
                    self.speak("Opening YouTube")
                    webbrowser.open("https://www.youtube.com")

            elif "search" in command or "google" in command:
                if "search" in command:
                    query = command.split("search", 1)[-1].strip()
                elif "google" in command:
                    query = command.split("google", 1)[-1].strip()
                else:
                    query = ""

                if query:
                    self.speak(f"Searching Google for {query}")
                    webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
                else:
                    self.speak("Opening Google")
                    webbrowser.open("https://www.google.com")

            elif "screenshot" in command or "screen shot" in command:
                self.take_screenshot()

            elif "open" in command:
                sites = {
                    "facebook": "https://www.facebook.com",
                    "instagram": "https://www.instagram.com",
                    "twitter": "https://www.twitter.com",
                    "gmail": "https://mail.google.com",
                    "whatsapp": "https://web.whatsapp.com",
                    "netflix": "https://www.netflix.com",
                    "amazon": "https://www.amazon.in",
                    "github": "https://www.github.com",
                    "google": "https://www.google.com",
                }
                opened = False
                for site, url in sites.items():
                    if site in command:
                        self.speak(f"Opening {site}")
                        webbrowser.open(url)
                        opened = True
                        break
                if not opened:
                    self.speak("I am not sure what to open. Please be more specific.")

            elif "joke" in command:
                jokes = [
                    "Why do programmers prefer dark mode? Because light attracts bugs.",
                    "Why did the computer go to the doctor? Because it had a virus.",
                    "Why was the robot calm? Because it had great emotional processing.",
                    "Why did the AI cross the road? To optimize the other side."
                ]
                self.speak(random.choice(jokes))

            elif "who are you" in command or "your name" in command:
                self.speak(f"I am {ASSISTANT_NAME}, your personal automated AI assistant.")

            elif any(word in command for word in ["stop", "exit", "quit", "bye", "goodbye"]):
                self.speak("Goodbye. Have a great day.")
                self.stop_assistant()

            else:
                self.speak("Let me think about that.")
                answer = self.ask_ai(command)
                self.speak(answer)

        except Exception as e:
            self._insert_response(f"Processing Error: {e}")
            self.status_var.set("Ready")

    # =====================================================
    # STOP
    # =====================================================
    def stop_assistant(self):
        self.stop_requested = True
        self.status_var.set("Stopped")
        try:
            if self.music_ready:
                pygame.mixer.music.stop()
        except Exception:
            pass
        self._insert_response("Assistant stopped by user.")


# =========================================================
# RUN APP
# =========================================================
def main():
    root = tk.Tk()
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    app = AIAssistantGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()