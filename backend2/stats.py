import random
import math
import matplotlib.pyplot as plt

BIAS_EXP = "exp"
BIAS_POWER = "power"
BIAS_EVEN = "even"

def auto_biased_sample(lst, n, base_bias=2.0, mode=BIAS_EXP, ceil_f=0.0):
    """
    Select n random elements from lst, favoring earlier ones,
    with automatic scaling and optional probability ceiling for the first X%.

    Parameters:
    - lst: input list
    - n: number of samples (n < len(lst))
    - base_bias: baseline strength (2–4 typical)
    - mode: 'exp' or 'power'
    - ceil_f: fraction (0–1) of list that shares same max probability

    Returns:
    - (sampled_elements, probability_distribution)
    """
    
    if n >= len(lst):
        return lst

    L = len(lst)
    if ceil_f < 0 or ceil_f > 1:
        raise ValueError("ceil_f must be between 0 and 1")

    # Compute base bias weights
    if mode == BIAS_EVEN:
        weights = [1.0] * L
    elif mode == BIAS_EXP:
        scale = L / (base_bias * 10)
        weights = [math.exp(-i / scale) for i in range(L)]
    elif mode == BIAS_POWER:
        weights = [(L - i) ** (base_bias * 2 / math.log10(L + 10)) for i in range(L)]
    else:
        raise ValueError("Invalid mode")

    # Apply probability ceiling
    if ceil_f > 0:
        cutoff = max(1, int(L * ceil_f))
        ceiling_value = weights[cutoff - 1]  # weight at the cutoff boundary
        for i in range(cutoff):
            weights[i] = ceiling_value  # flatten first segment

    # Normalize weights for random.choices
    total = sum(weights)
    probs = [w / total for w in weights]

    # Weighted sample (unique)
    chosen_indices = set()
    while len(chosen_indices) < n:
        idx = random.choices(range(L), weights=probs, k=1)[0]
        chosen_indices.add(idx)

    return [lst[i] for i in sorted(chosen_indices)]


def plot_auto_bias(length=100, base_bias=3.0, mode=BIAS_EXP, ceil_f=0.1):
    """Plot the resulting bias distribution with an optional flat top."""
    x = range(length)

    if mode == BIAS_EXP:
        scale = length / (base_bias * 10)
        weights = [math.exp(-i / scale) for i in range(length)]
    else:
        weights = [(length - i) ** (base_bias * 2 / math.log10(length + 10)) for i in range(length)]

    if ceil_f > 0:
        cutoff = max(1, int(length * ceil_f))
        ceiling_value = weights[cutoff - 1]
        for i in range(cutoff):
            weights[i] = ceiling_value

    total = sum(weights)
    probs = [w / total for w in weights]

    plt.figure(figsize=(9, 4))
    plt.plot(x, probs, label=f"{mode}, bias={base_bias}, flat={int(ceil_f*100)}%")
    plt.axvline(x=cutoff, color='r', linestyle='--', label=f"{int(ceil_f*100)}% cutoff")
    plt.title("Auto-Scaled Bias Distribution with Flat Top")
    plt.xlabel("Index (0 = start of list)")
    plt.ylabel("Selection Probability")
    plt.legend()
    plt.grid(True)
    plt.show()


# Example usage
if __name__ == "__main__":
    links = [f"link_{i}" for i in range(1, 101)]

    # Select with a 10% ceiling (first 10 links have same top probability)
    selected, probs = auto_biased_sample(
        links, n=8, base_bias=3.0, mode=BIAS_EXP, ceil_f=0.1
    )

    print("Biased selection:", selected)
    plot_auto_bias(length=100, base_bias=3.0, mode=BIAS_EXP, ceil_f=0.1)
