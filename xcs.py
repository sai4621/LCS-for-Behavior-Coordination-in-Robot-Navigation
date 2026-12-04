"""A compact accuracy-based XCS for fixed-length binary observations.

Pure Python; independent of Webots. Actions are behavior IDs 0..3.
The agent learns one transition at a time via select_action and update.
"""
from dataclasses import asdict, dataclass
import json
import math
import random
from pathlib import Path
ACTIONS = ('GO_TO_GOAL', 'AVOID_OBSTACLE', 'FOLLOW_LEFT_WALL', 'FOLLOW_RIGHT_WALL')

@dataclass
class Classifier:
    condition: str
    action: int
    prediction: float = 0.0
    error: float = 0.0
    fitness: float = 0.01
    experience: int = 0
    numerosity: int = 1
    action_set_size: float = 1.0
    timestamp: int = 0

    def matches(self, state):
        return len(self.condition) == len(state) and all((bit == '#' or bit == observed for bit, observed in zip(self.condition, state)))

PARAMETERS = {'max_population': int, 'epsilon': float, 'learning_rate': float, 'gamma': float, 'wildcard_probability': float, 'ga_threshold': int, 'crossover_probability': float, 'mutation_probability': float, 'error_threshold': float, 'accuracy_alpha': float, 'accuracy_nu': float, 'deletion_threshold': int}

def parse_parameters(text):
    """'gamma=0.8,error_threshold=5' -> {'gamma': 0.8, 'error_threshold': 5.0}, for XCS(**parameters)."""
    parameters = {}
    for item in filter(None, (part.strip() for part in (text or '').split(','))):
        name, sep, value = item.partition('=')
        name = name.strip()
        if not sep or name not in PARAMETERS:
            raise ValueError(f'unknown XCS setting {item!r}, use name=value with one of {", ".join(PARAMETERS)}')
        parameters[name] = PARAMETERS[name](value.strip())
    return parameters

class XCS:

    def __init__(self, state_length, *, seed=42, max_population=2000, epsilon=0.1, learning_rate=0.2, gamma=0.95, wildcard_probability=0.33, ga_threshold=25, crossover_probability=0.8, mutation_probability=0.04, error_threshold=10.0, accuracy_alpha=0.1, accuracy_nu=5.0, deletion_threshold=20):
        if not isinstance(state_length, int) or isinstance(state_length, bool) or state_length < 1:
            raise ValueError('state_length must be a positive integer')
        if not isinstance(max_population, int) or max_population < len(ACTIONS):
            raise ValueError('max_population must allow at least one classifier per action')
        for name, value in (('epsilon', epsilon), ('learning_rate', learning_rate), ('gamma', gamma), ('wildcard_probability', wildcard_probability), ('crossover_probability', crossover_probability), ('mutation_probability', mutation_probability)):
            if not isinstance(value, (int, float)) or not math.isfinite(value) or (not 0 <= value <= 1):
                raise ValueError(f'{name} must be a finite number in [0, 1]')
        if learning_rate == 0:
            raise ValueError('learning_rate must be positive')
        if not isinstance(ga_threshold, int) or ga_threshold < 0:
            raise ValueError('ga_threshold must be a nonnegative integer')
        if not isinstance(deletion_threshold, int) or deletion_threshold < 0:
            raise ValueError('deletion_threshold must be a nonnegative integer')
        if not math.isfinite(error_threshold) or error_threshold <= 0:
            raise ValueError('error_threshold must be positive')
        if not math.isfinite(accuracy_alpha) or accuracy_alpha <= 0:
            raise ValueError('accuracy_alpha must be positive')
        if not math.isfinite(accuracy_nu) or accuracy_nu <= 0:
            raise ValueError('accuracy_nu must be positive')
        self.state_length = state_length
        self.max_population = max_population
        self.epsilon = float(epsilon)
        self.learning_rate = float(learning_rate)
        self.gamma = float(gamma)
        self.wildcard_probability = float(wildcard_probability)
        self.ga_threshold = ga_threshold
        self.crossover_probability = float(crossover_probability)
        self.mutation_probability = float(mutation_probability)
        self.error_threshold = float(error_threshold)
        self.accuracy_alpha = float(accuracy_alpha)
        self.accuracy_nu = float(accuracy_nu)
        self.deletion_threshold = deletion_threshold
        self.rng = random.Random(seed)
        self.population = []
        self.steps = 0
        self.training = {}  # how the controller trains this population (decisions.py), saved with it
        self.condensing = False  # GA copies parents without crossover or mutation (checkpoints.py)

    def _check_state(self, state):
        if not isinstance(state, str) or len(state) != self.state_length or any((ch not in '01' for ch in state)):
            raise ValueError(f'state must be a {self.state_length}-character binary string')

    def _check_action(self, action):
        if not isinstance(action, int) or isinstance(action, bool) or (not 0 <= action < len(ACTIONS)):
            raise ValueError(f'action must be an integer from 0 to {len(ACTIONS) - 1}')

    def get_match_set(self, state, *, cover=True):
        self._check_state(state)
        matches = [rule for rule in self.population if rule.matches(state)]
        if cover:
            covered_actions = {rule.action for rule in matches}
            # new rules start at the match set's action set size so deletion doesn't favour them
            matched = sum((rule.numerosity for rule in matches))
            action_set_size = sum((rule.action_set_size * rule.numerosity for rule in matches)) / matched if matched else 1.0
            for action in range(len(ACTIONS)):
                if action not in covered_actions:
                    condition = ''.join(('#' if self.rng.random() < self.wildcard_probability else bit for bit in state))
                    rule = Classifier(condition=condition, action=action, action_set_size=action_set_size, timestamp=self.steps)
                    self._insert(rule)
                    matches.append(next((existing for existing in self.population if existing.condition == condition and existing.action == action)))
        return matches

    def _insert(self, rule):
        for existing in self.population:
            if existing.condition == rule.condition and existing.action == rule.action:
                existing.numerosity += rule.numerosity
                return
        self.population.append(rule)

    def seed(self, rules):
        """Add hand-written (condition, action, prediction) rules to start learning from."""
        for condition, action, prediction in rules:
            if len(condition) != self.state_length or any((bit not in '01#' for bit in condition)):
                raise ValueError(f'seed condition must be {self.state_length} characters of 0, 1 or #')
            self._check_action(action)
            # trusted from the start: full fitness so new covering rules don't dilute them, and past the
            # 1/experience averaging so the first reward doesn't overwrite the prediction
            self._insert(Classifier(condition=condition, action=action, prediction=float(prediction), fitness=1.0, experience=round(1 / self.learning_rate), timestamp=self.steps))

    def prediction_array(self, match_set):
        result = {}
        for action in range(len(ACTIONS)):
            relevant = [rule for rule in match_set if rule.action == action]
            weight = sum((rule.fitness for rule in relevant))
            if weight > 0:
                result[action] = sum((rule.prediction * rule.fitness for rule in relevant)) / weight
        return result

    def select_action(self, state, *, explore=True):
        predictions = self.prediction_array(self.get_match_set(state, cover=True))
        if explore and self.rng.random() < self.epsilon:
            return self.rng.randrange(len(ACTIONS))
        highest = max(predictions.values())
        best = [action for action, value in predictions.items() if math.isclose(value, highest, rel_tol=1e-12, abs_tol=1e-12)]
        return self.rng.choice(best)

    def update(self, state, action, reward, next_state, done, discount=None):
        """Learn one transition (s,a,r,s',terminal). Next state may be None only if terminal.

        discount replaces gamma for the next state's value, e.g. gamma**k after a k-step behavior."""
        self._check_state(state)
        self._check_action(action)
        if not isinstance(done, bool):
            raise ValueError('done must be boolean')
        if not isinstance(reward, (int, float)) or not math.isfinite(reward):
            raise ValueError('reward must be finite')
        if not done:
            self._check_state(next_state)
        elif next_state is not None:
            self._check_state(next_state)
        match_set = self.get_match_set(state, cover=True)
        action_set = [rule for rule in match_set if rule.action == action]
        if not action_set:
            raise RuntimeError('action set unexpectedly empty')
        if done:
            target = float(reward)
        else:
            following = self.get_match_set(next_state, cover=True)
            target = float(reward) + (self.gamma if discount is None else discount) * max(self.prediction_array(following).values())
        total_numerosity = sum((rule.numerosity for rule in action_set))
        for rule in action_set:
            rule.experience += 1
            rate = 1 / rule.experience if rule.experience < 1 / self.learning_rate else self.learning_rate
            previous_prediction = rule.prediction
            rule.error += rate * (abs(target - previous_prediction) - rule.error)
            rule.prediction += rate * (target - previous_prediction)
            rule.action_set_size += rate * (total_numerosity - rule.action_set_size)
        accuracies = []
        for rule in action_set:
            accuracy = 1.0 if rule.error < self.error_threshold else self.accuracy_alpha * (rule.error / self.error_threshold) ** (-self.accuracy_nu)
            accuracies.append(accuracy)
        accuracy_total = sum((acc * rule.numerosity for acc, rule in zip(accuracies, action_set)))
        for rule, acc in zip(action_set, accuracies):
            rule.fitness += self.learning_rate * (acc * rule.numerosity / accuracy_total - rule.fitness)
        self.steps += 1
        self._run_ga(action_set, state)
        self._delete_excess()

    def _run_ga(self, action_set, state):
        count = sum((rule.numerosity for rule in action_set))
        mean_timestamp = sum((rule.timestamp * rule.numerosity for rule in action_set)) / count
        if self.steps - mean_timestamp < self.ga_threshold:
            return
        for rule in action_set:
            rule.timestamp = self.steps
        parents = self.rng.choices(action_set, weights=[max(rule.fitness, 1e-12) for rule in action_set], k=2)
        children = [Classifier(condition=parent.condition, action=parent.action, prediction=parent.prediction, error=parent.error, fitness=max(parent.fitness * 0.1, 1e-12), action_set_size=parent.action_set_size, timestamp=self.steps) for parent in parents]
        if not self.condensing and self.rng.random() < self.crossover_probability:
            first = self.rng.randrange(self.state_length + 1)
            second = self.rng.randrange(first, self.state_length + 1)
            left, right = children
            a, b = (left.condition, right.condition)
            left.condition = a[:first] + b[first:second] + a[second:]
            right.condition = b[:first] + a[first:second] + b[second:]
            mean_prediction = (parents[0].prediction + parents[1].prediction) / 2
            mean_error = (parents[0].error + parents[1].error) / 2
            for child in children:
                child.prediction, child.error = (mean_prediction, mean_error)
        for child in children:
            if not self.condensing:
                bits = list(child.condition)
                for i, bit in enumerate(bits):
                    if self.rng.random() < self.mutation_probability:
                        bits[i] = state[i] if bit == '#' else '#'
                child.condition = ''.join(bits)
            self._insert(child)

    def _delete_excess(self):
        while sum((rule.numerosity for rule in self.population)) > self.max_population:
            total_fitness = sum((rule.fitness for rule in self.population))
            total_numerosity = sum((rule.numerosity for rule in self.population))
            average_fitness = total_fitness / total_numerosity
            weights = []
            for rule in self.population:
                vote = rule.action_set_size * rule.numerosity
                if rule.experience > self.deletion_threshold and rule.fitness / rule.numerosity < 0.1 * average_fitness:
                    vote *= average_fitness / max(rule.fitness / rule.numerosity, 1e-12)
                weights.append(max(vote, 1e-12))
            chosen = self.rng.choices(self.population, weights=weights, k=1)[0]
            chosen.numerosity -= 1
            if chosen.numerosity == 0:
                self.population.remove(chosen)

    def stats(self):
        total = sum((rule.numerosity for rule in self.population))
        mean_experience = sum((rule.experience * rule.numerosity for rule in self.population)) / total if total else 0.0
        experienced = sum((1 for rule in self.population if rule.experience > self.deletion_threshold))
        return {'rules': len(self.population), 'numerosity': total, 'mean_experience': mean_experience, 'experienced': experienced}

    def save(self, path):
        data = {'version': 1, 'state_length': self.state_length, 'steps': self.steps, 'parameters': {name: getattr(self, name) for name in PARAMETERS}, 'training': self.training, 'population': [asdict(rule) for rule in self.population]}
        Path(path).write_text(json.dumps(data, indent=2), encoding='utf-8')

    @classmethod
    def load(cls, path, *, seed=42):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        if data.get('version') != 1:
            raise ValueError('unsupported XCS save version')
        agent = cls(data['state_length'], seed=seed, **data['parameters'])
        agent.steps = int(data['steps'])
        agent.training = dict(data.get('training', {}))
        agent.population = [Classifier(**entry) for entry in data['population']]
        for rule in agent.population:
            if len(rule.condition) != agent.state_length or any((bit not in '01#' for bit in rule.condition)):
                raise ValueError('invalid classifier condition in save file')
            agent._check_action(rule.action)
            if rule.numerosity < 1 or not math.isfinite(rule.fitness) or rule.fitness <= 0:
                raise ValueError('invalid classifier numerosity or fitness')
        if sum((rule.numerosity for rule in agent.population)) > agent.max_population:
            raise ValueError('saved population exceeds configured limit')
        return agent