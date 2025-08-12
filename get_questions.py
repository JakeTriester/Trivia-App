import requests
import json
import tkinter as tk
import time
import os
import random
from html import unescape
from duckduckgo_search import DDGS
from PIL import Image, ImageTk
from io import BytesIO
import re
import threading

"""Things to add:
- Add other categories than movies
"""



# Get folder where this script is located
script_dir = os.path.dirname(os.path.abspath(__file__))

# Create full path to the file inside the script's folder
file_path = os.path.join(script_dir, "questions.json")


# easy_url = "https://opentdb.com/api.php?amount=50&category=11&difficulty=easy&type=multiple"
# medium_url = "https://opentdb.com/api.php?amount=50&category=11&difficulty=medium&type=multiple"
# hard_url = "https://opentdb.com/api.php?amount=50&category=11&difficulty=hard&type=multiple"

TMDB_API_KEY = "6f56c25270a375d9314f820df97fde0b"

def extract_movie_candidates(text):
    #Use regex to find movie titles in different forms
    #In quotes
    quoted = re.findall(r'["\']([^"\']+)["\']', text)

    #Have (YEAR) after it
    paren = re.findall(r'([\w\s\'":-]+?)\s*(?:movie\s*)?\((\d{4})\)', text)

    #Capitalized words
    capitalized = re.findall(r'\b(?:[A-Z][a-z]+\s){1,4}[A-Z][a-z]+', text)

    candidates = quoted + paren + capitalized
    return list(set(dict.fromkeys(candidates))) #remove any duplicates

def search_tmdb(query):
    url = f'https://api.themoviedb.org/3/search/movie'
    params = {'api_key': TMDB_API_KEY, 'query': query, 'language': 'en-US'}
    response = requests.get(url, params=params)
    if response.status_code == 200:
        results = response.json().get('results')
        if results:
            return results[0]  # Return the first result
    return None

def get_tmdb_image_url(movie):
    if movie and movie.get("poster_path"):
        return f"https://image.tmdb.org/t/p/w500{movie['poster_path']}"
    return None

def find_movie_image(question):
    candidates = extract_movie_candidates(question)
    for candidate in candidates:
        movie = search_tmdb(candidate)
        if movie:
            return get_tmdb_image_url(movie)
    return None



#Use duckduckgo to find first image of a search term
def get_first_image_url(query):
    with DDGS() as ddgs:
        results = ddgs.images(query, max_results=1)
        for result in results:
            return result["image"]
    return None

class TriviaApp:
    def __init__(self, root):
        self.root = root
        self.score = 0
        self.current_q = 0
        self.answered = False
        self.image_label = None
        self.tk_image = None
        self.how_many = None
        self.game_over = False
        self.first_run = True
        # random.shuffle(self.questions)

        self.root.title("Fast Fingers")
        self.buttons = []
        self.home_screen()
    
    def next_question(self):
        self.feedback_label.config(text="")
        self.image_label.config(image="", text="")
        self.time_label.config(text="")
        if self.current_q >= self.how_many: #5 question limit for testing
            self.game_over = True
            self.question_label.config(text=f"Game Over! Final Score: {self.score} / {self.how_many}")
            for btn in self.buttons:
                btn.pack_forget()
            self.buttons = []
            self.next_button.pack_forget()
            self.score_label.pack_forget()
            self.first_run = False
            self.score = 0
            self.current_q = 0
            self.answered = False
            self.image_label = None
            self.tk_image = None
            self.how_many = None
            self.game_over = False
            self.restart_btn = tk.Button(self.root, text="Restart", command=self.home_screen)
            self.buttons.append(self.restart_btn)
            self.exit_btn = tk.Button(self.root, text="Exit", command=self.root.quit)
            self.buttons.append(self.exit_btn)
            for btn in self.buttons:
                btn.pack(pady=5)
            return
        
        self.game_over = False
        self.answered = False
        q = self.questions[self.current_q]
        self.question_label.config(text=q['question'])

        def countdown(question_index):
            for i in range (5, 0, -1):
                if self.answered or self.game_over or self.current_q != question_index:
                    return
                self.time_label.config(text=f"Time left: {i} seconds", fg = "blue")
                time.sleep(1)
            # self.time_label.config(text="Time's up!", fg="red")
            if not self.answered and not self.game_over and self.current_q == question_index:
                self.time_label.config(text=f"Time left: {0} seconds", fg = "red")
                self.feedback_label.config(text=f"Time's up! Correct answer: {q['answer']}", fg="red")
                self.answered = True
                self.current_q += 1
                self.score_label.config(text=f"Score: {self.score} / {self.current_q}")
        
        
        # First image from looking up full question
        def fetch_image():
            if self.game_over:
                return
            self.image_label.config(text="Loading image...")
            # img_url = get_first_image_url(q['question']) #duckduckgo
            img_url = find_movie_image(q['question'])  # TMDB API
            if self.game_over:
                return
            if img_url:
                self.display_image(img_url)
            else:
                self.image_label.config(text="No image found.", image="")
            #Start countdown timer in here so it runs after image generated
            threading.Thread(target=lambda: countdown(self.current_q), daemon=True).start()
        
        # Use threading so app can still be used while fetching image
        threading.Thread(target=fetch_image, daemon=True).start()

        for i, option in enumerate(q['options']):
            self.buttons[i].config(text=option)
    
    def check_answer(self, idx):
        if self.answered:
            return
        self.answered = True
        correct = self.questions[self.current_q]['answer']
        selected = self.buttons[idx].cget('text')
        if selected == correct:
            self.score +=1
            self.feedback_label.config(text="Correct!", fg="green")
        else:
            self.feedback_label.config(text=f"Wrong! Correct answer: {correct}", fg ="red")
        self.current_q +=1
        self.score_label.config(text=f"Score: {self.score} / {self.current_q}")

    def home_screen(self):
        if not self.first_run:
            self.root.geometry("")
            self.question_label.pack_forget()
            for btn in self.buttons:
                btn.pack_forget()
            self.buttons = []
            for widget in self.root.winfo_children():
                widget.pack_forget()

        self.question_label = tk.Label(root, text="", wraplength=400, font=("Helvetica", 14))
        self.question_label.pack(pady=20)

        self.question_label.config(text="Welcome to the Fast Fingers trivia game where you have to answer in under 5 seconds!\n\n Choose a difficulty:")

        easy_btn = tk.Button(self.root, text="Start Easy Questions!", width=40, command=lambda: self.how_many_questions('easy'))
        easy_btn.pack(pady=20)
        self.buttons.append(easy_btn)

        medium_btn = tk.Button(self.root, text="Start Medium Questions!", width=40, command=lambda: self.how_many_questions('medium'))
        medium_btn.pack(pady=20)
        self.buttons.append(medium_btn)

        hard_btn = tk.Button(self.root, text="Start Hard Questions!", width=40, command=lambda: self.how_many_questions('hard'))
        hard_btn.pack(pady=20)
        self.buttons.append(hard_btn)
        
    
    def start_game(self, difficulty):
        self.how_many_entry.pack_forget()
        self.start_btn.pack_forget()
        self.question_label.pack_forget()
        url = f'https://opentdb.com/api.php?amount=46&category=11&difficulty={difficulty}&type=multiple' #for whatever reason 46 is the most hard category questions I can retrieve
        response = requests.get(url)
        data = response.json()

        if not data.get("results"):
            self.question_label.config(text="No questions found for this difficulty. Try a lower amount or different difficulty.")
            return
        with open("questions.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        
        self.questions = []
        for question in data["results"]:
            question['question'] = unescape(question['question'])
            question['correct_answer'] = unescape(question['correct_answer'])

            a1 = str(unescape(question['incorrect_answers'][0]))
            a2 = str(unescape(question['incorrect_answers'][1]))
            a3 = str(unescape(question['incorrect_answers'][2]))

            question['options'] = [a1, a2, a3, question['correct_answer']]
            random.shuffle(question['options'])
            


            self.questions.append({
                'question': question['question'],
                'options': question['options'],
                'answer': question['correct_answer']
            })
        random.shuffle(self.questions)
        
        for btn in self.buttons:
            btn.pack_forget()
    

        self.question_label = tk.Label(root, text="", wraplength=400, font=("Helvetica", 14))
        self.question_label.pack(pady=20)

        self.score_label = tk.Label(root, text=f"Score: {self.score}", font=("Helvetica", 12))
        self.score_label.pack(pady=5)

        self.time_label = tk.Label(root, text="", font=("Helvetica", 12))
        self.time_label.pack(pady=5)

        self.image_label = tk.Label(root)
        self.image_label.pack(pady=10)

        self.buttons = []
        for _ in range(4):
            btn = tk.Button(root, text="", width=40, command=lambda i=_: self.check_answer(i))
            btn.pack(pady=5)
            self.buttons.append(btn)

        self.feedback_label = tk.Label(root, text="", font=("Helvetica", 12))
        self.feedback_label.pack(pady=10)

        self.next_button = tk.Button(root, text="Next", command=self.next_question)
        self.next_button.pack(pady=5)

        self.next_question()

    def display_image(self, url):
        try:
            if not self.image_label:
                return
            response = requests.get(url)
            img_data = response.content
            image = Image.open(BytesIO(img_data))#.resize((300, 200))
            image.thumbnail((300, 200), Image.Resampling.LANCZOS)  # Resize while maintaining aspect ratio
            self.tk_image = ImageTk.PhotoImage(image)
            self.image_label.config(image=self.tk_image)
        except Exception as e:
            if self.game_over:
                return
            print("Image error:", e)
            self.image_label.config(text="Error loading image.", image="", fg = 'red')
    
    def how_many_questions(self, difficulty):
        self.question_label.pack_forget()
        for btn in self.buttons:
            btn.pack_forget()

        self.question_label = tk.Label(root, text="How many questions would you like to answer? (1-45)", wraplength=400, font=("Helvetica", 14))
        self.question_label.pack(pady=20)

        self.how_many_entry = tk.Entry(root)
        self.how_many_entry.pack(pady=10)
        self.start_btn = tk.Button(root, text="Start Game", command=lambda: self.check_start_button(difficulty))
        self.start_btn.pack(pady=20)

    def check_start_button(self, difficulty):
        value = self.how_many_entry.get()
        if value.isdigit():
            num = int(value)
            if 1 <= num <= 45:
                self.how_many = num
                self.start_game(difficulty)
                return True
        self.question_label.config(text="Please enter a valid number between 1 and 45.")
        return False
    

root = tk.Tk()
app = TriviaApp(root)
root.mainloop()
