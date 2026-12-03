from random import Random

from sklearn.ensemble import IsolationForest


def train_detector():
    random = Random(17)
    normal_error_rates = [[random.uniform(0, 0.08)] for _ in range(128)]
    return IsolationForest(random_state=17, contamination=0.05).fit(normal_error_rates)


detector = train_detector()


def flags_anomaly(error_rate: float) -> bool:
    return bool(detector.predict([[error_rate]])[0] == -1)
