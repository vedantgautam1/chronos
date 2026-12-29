def clamp(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x

def mean(xs):
    return sum(xs) / len(xs)

def is_adult(age):
    return age >= 18
