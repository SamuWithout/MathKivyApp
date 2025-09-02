import random
from functools import partial
from fractions import Fraction
import math

from kivy.app import App
from kivy.lang import Builder
from kivy.properties import StringProperty, NumericProperty, ListProperty
from kivy.clock import Clock
from kivy.uix.screenmanager import ScreenManager
from kivy.factory import Factory


class RootManager(ScreenManager):
    pass
  
class MateQuizApp(App):
    title = 'SIGMA'
    
    #Intento de modularización
    # Estado del juego
    difficulty = StringProperty('easy')
    difficulty_label = StringProperty('Dificultad: Fácil')
    total_questions = NumericProperty(10)
    current_index = NumericProperty(0)
    score = NumericProperty(0)
    accuracy = NumericProperty(0.0)
    
    # Pregunta actual
    current_question = StringProperty('')
    current_answer = StringProperty('')  # ahora es string para manejar fracciones/texto
    current_choices = ListProperty([])
    
    colors = {
        'bg': (0.09, 0.17, 0.28, 1),        # azul oscuro
        'header': (0.08, 0.29, 0.49, 1),    # azul medio
        'footer': (0.07, 0.24, 0.41, 1),
        'primary': (0.12, 0.45, 0.84, 1),   # botón
        'primary_dark': (0.09, 0.35, 0.68, 1),
        'card': (0.11, 0.33, 0.58, 1),
        'choice_bg': (0.12, 0.45, 0.84, 0.9),
        'choice_bg_pressed': (0.09, 0.35, 0.68, 1),
    }
#------------------------------------------------------------------------------------------------
    # Paleta de colores (azules)
    colors = {
        'bg': (0.09, 0.17, 0.28, 1),        # azul oscuro
        'header': (0.08, 0.29, 0.49, 1),    # azul medio
        'footer': (0.07, 0.24, 0.41, 1),
        'primary': (0.12, 0.45, 0.84, 1),   # botón
        'primary_dark': (0.09, 0.35, 0.68, 1),
        'card': (0.11, 0.33, 0.58, 1),
        'choice_bg': (0.12, 0.45, 0.84, 0.9),
        'choice_bg_pressed': (0.09, 0.35, 0.68, 1),
    }
    
    # Temporizador
    time_per_question = NumericProperty(15)
    time_left = NumericProperty(15)
    _timer_ev = None

    def build(self):
        return Builder.load_file("interfaz.kv") #Lamma al archivo interfaz.kv que contiene la interfaz de la app

    # --- Navegación básica ---
    def set_difficulty(self, level: str):
        mapping = {
            'easy': 'Dificultad: Fácil',
            'medium': 'Dificultad: Intermedio',
            'hard': 'Dificultad: Difícil',
        }
        self.difficulty = level
        self.difficulty_label = mapping.get(level, 'Dificultad: Fácil')

    def start_game(self):
        self.score = 0
        self.current_index = 0
        self.time_left = self.time_per_question
        self.root.current = 'game'
        self._prepare_question()
        self._start_timer()

    def restart(self):
        self.start_game()

    def go_home(self):
        self._cancel_timer()
        self.root.current = 'home'

    def end_game(self):
        self._cancel_timer()
        self._compute_accuracy()
        self.root.current = 'result'

    # --- Lógica de preguntas ---
    def _prepare_question(self):
        q, ans, options = self._generate_question(self.difficulty)
        self.current_question = q
        self.current_answer = ans
        self.current_choices = options
        self._render_choices()

    def _render_choices(self):
        grid = self.root.get_screen('game').ids.choices_grid
        grid.clear_widgets()
        # Crear botones de opciones usando Factory para instanciar la regla ChoiceButton
        for val in self.current_choices:
            btn = Factory.ChoiceButton(text=str(val))
            btn.bind(on_release=partial(self._on_choice, str(val)))
            grid.add_widget(btn)

    def _on_choice(self, val, *_):
        correct = (val == self.current_answer)
        if correct:
            self.score += 1
        # Ir a la siguiente o terminar
        self._next_question()

    def skip_question(self):
        self._next_question()

    def _next_question(self):
        self._reset_timer()
        self.current_index += 1
        if self.current_index >= self.total_questions:
            self.end_game()
        else:
            self._prepare_question()

    # --- Temporizador ---
    def _start_timer(self):
        self._cancel_timer()
        self.time_left = self.time_per_question
        self._timer_ev = Clock.schedule_interval(self._tick, 1.0)

    def _reset_timer(self):
        self.time_left = self.time_per_question

    def _cancel_timer(self):
        if self._timer_ev is not None:
            self._timer_ev.cancel()
            self._timer_ev = None

    def _tick(self, dt):
        self.time_left -= 1
        if self.time_left <= 0:
            # Tiempo agotado: cuenta como incorrecto y pasa a la siguiente
            self._next_question()

    def _compute_accuracy(self):
        if self.total_questions > 0:
            self.accuracy = self.score / float(self.total_questions)
        else:
            self.accuracy = 0.0

    # --- Generación de preguntas (Lógica para todos los niveles) ---
    def _generate_question(self, level: str):
        if level == 'easy':
            q_type = random.choice(['arithmetic', 'fraction', 'linear', 'sqrt'])
            if q_type == 'arithmetic':
                op = random.choice(['+', '-', '×'])
                a = random.randint(1, 20)
                b = random.randint(1, 20)
                if op == '-' and a < b:
                    a, b = b, a
                ans = 0
                if op == '+': ans = a + b
                elif op == '-': ans = a - b
                else: ans = a * b
                q = f"{a} {op} {b} = ?"
                ans_str = str(ans)
                options = self._make_choices(ans_str, 'easy', q_type)
                return q, ans_str, options
            if q_type == 'fraction':
                d = random.choice([2, 3, 4, 5])
                n1, n2 = random.randint(1, d - 1), random.randint(1, d - 1)
                op = random.choice(['+', '-'])
                f1, f2 = Fraction(n1, d), Fraction(n2, d)
                if op == '+':
                    res = f1 + f2
                    q = f"{n1}/{d} + {n2}/{d} = ?"
                else:
                    if f1 < f2: f1, f2, n1, n2 = f2, f1, n2, n1
                    res = f1 - f2
                    q = f"{n1}/{d} - {n2}/{d} = ?"
                ans_str = str(res) if res.denominator != 1 else str(res.numerator)
                options = self._make_choices(ans_str, 'easy', q_type, base_fraction=res)
                return q, ans_str, options
            if q_type == 'linear':
                a = random.randint(1, 9)
                x = random.randint(0, 12)
                b = random.randint(0, 9)
                c = a * x + b
                q = f"{a}x + {b} = {c}. ¿x = ?"
                ans_str = str(x)
                options = self._make_choices(ans_str, 'easy', q_type)
                return q, ans_str, options
            if q_type == 'sqrt':
                k = random.randint(2, 12)
                n = k * k
                q = f"√{n} = ?"
                ans_str = str(k)
                options = self._make_choices(ans_str, 'easy', q_type)
                return q, ans_str, options

        elif level == 'medium':
            q_type = random.choice(['quadratic', 'system', 'slope'])
            if q_type == 'quadratic':
                x1 = random.randint(-5, 5)
                x2 = random.randint(-5, 5)
                b = -(x1 + x2)
                c = x1 * x2
                q = f"x² {self._format_term(b)}x {self._format_term(c, is_last=True)} = 0. ¿Cuál es una solución para x?"
                ans_str = str(random.choice([x1, x2]))
                options = self._make_choices(ans_str, 'medium', q_type)
                return q, ans_str, options
            if q_type == 'system':
                x = random.randint(1, 5)
                y = random.randint(1, 5)
                a1 = random.randint(1, 3)
                b1 = random.randint(1, 3)
                c1 = a1 * x + b1 * y
                a2 = random.randint(1, 3)
                b2 = random.randint(1, 3)
                c2 = a2 * x + b2 * y
                q = f"Sistema:\n{a1}x + {b1}y = {c1}\n{a2}x + {b2}y = {c2}\n¿Cuál es el valor de x?"
                ans_str = str(x)
                options = self._make_choices(ans_str, 'medium', q_type)
                return q, ans_str, options
            if q_type == 'slope':
                x1, y1 = random.randint(-5, 5), random.randint(-5, 5)
                x2, y2 = random.randint(-5, 5), random.randint(-5, 5)
                while x1 == x2: # Evitar división por cero
                    x2 = random.randint(-5, 5)
                ans = (y2 - y1) / (x2 - x1)
                q = f"¿Cuál es la pendiente de la recta que pasa por ({x1},{y1}) y ({x2},{y2})?"
                ans_str = str(round(ans, 2))
                options = self._make_choices(ans_str, 'medium', q_type)
                return q, ans_str, options
        
        elif level == 'hard':
            q_type = random.choice(['logarithm', 'trigonometry', 'word_problem'])
            if q_type == 'logarithm':
                base = random.choice([2, 3, 4, 5, 10])
                exp = random.randint(1, 4)
                val = base ** exp
                q = f"log{base}({val}) = ?"
                ans_str = str(exp)
                options = self._make_choices(ans_str, 'hard', q_type)
                return q, ans_str, options
            if q_type == 'trigonometry':
                func = random.choice(['sin', 'cos', 'tan'])
                deg = random.choice([0, 30, 45, 60, 90])
                rad = math.radians(deg)
                ans = 0
                if func == 'sin': ans = math.sin(rad)
                elif func == 'cos': ans = math.cos(rad)
                elif func == 'tan': ans = math.tan(rad)
                q = f"{func}({deg}°) = ?"
                ans_str = str(round(ans, 2))
                options = self._make_choices(ans_str, 'hard', q_type)
                return q, ans_str, options
            if q_type == 'word_problem':
                price = random.randint(10, 50) * 10
                discount_pct = random.choice([10, 15, 20])
                ans = price * (1 - discount_pct/100)
                q = f"Un producto cuesta Gs. {price}. Si hay un {discount_pct}% de descuento, ¿cuál es el nuevo precio?"
                ans_str = str(int(ans))
                options = self._make_choices(ans_str, 'hard', q_type)
                return q, ans_str, options

        # Fallback
        a = random.randint(1, 100)
        b = random.randint(1, 100)
        q = f"{a} + {b} = ?"
        ans_str = str(a + b)
        options = self._make_choices(ans_str, 'easy', 'arithmetic')
        return q, ans_str, options
    
    def _format_term(self, val, is_last=False):
        if val > 0:
            return f"+ {val}" if not is_last else f"+ {val}"
        elif val < 0:
            return f"- {-val}"
        return ""

    def _make_choices(self, ans_str: str, level: str, q_type: str, base_fraction: Fraction = None):
        """
        Genera 4 opciones (strings) incluyendo la correcta.
        """
        choices = {ans_str}

        if q_type == 'fraction' and base_fraction is not None:
            while len(choices) < 4:
                delta_num = random.choice([-1, 1]) * random.randint(1, 2)
                delta_den = random.choice([-1, 1]) * random.randint(0, 1)
                cand = Fraction(base_fraction.numerator + delta_num, max(1, base_fraction.denominator + delta_den))
                cand_str = str(cand) if cand.denominator != 1 else str(cand.numerator)
                choices.add(cand_str)
        else:
            try:
                val = float(ans_str)
            except ValueError:
                val = 0.0
            spread = {'easy': 5, 'medium': 15, 'hard': 40}.get(level, 10)
            while len(choices) < 4:
                delta = random.randint(1, max(1, spread))
                cand = val + random.choice([-1, 1]) * delta
                # Para floats, redondea a 2 decimales para que coincida con la respuesta
                cand_str = str(round(cand, 2))
                choices.add(cand_str)

        lst = list(choices)
        random.shuffle(lst)
        return lst

if __name__ == '__main__':
    MateQuizApp().run()