import random, string
def generate_tracking_number(): return "MZ-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
