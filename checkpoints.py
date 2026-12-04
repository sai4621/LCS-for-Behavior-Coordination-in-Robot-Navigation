"""Population snapshots during training, and picking one on validation episodes.

The population left after the last training episode isn't always a good one: in
the open arena 2 of 6 runs ended on "always go to goal" (16% of goals) after
reaching the goal in 56-60% of their training episodes. xcs_train --checkpoint N
saves a copy of the population every N episodes. run_protocol.py then runs each
copy on VALIDATION_SEED episodes, which neither training (seeds 0, 1, ...) nor
evaluation (seed 1000) uses, and evaluates the best copy.

--condense C turns the last C training episodes into condensation (Wilson 1998):
the GA keeps reproducing the fittest rules but without crossover or mutation, so
the population settles on what it has learned instead of drifting.
"""
VALIDATION_SEED = 2000


def path(model, episode):
    """models/seeded_r0.json, 50 -> models/seeded_r0_ep0050.json"""
    return model.with_name(f"{model.stem}_ep{episode:04d}{model.suffix}")


def candidates(model, train_episodes, every):
    """(episode, population file) for every copy a training run leaves; the last one is the model itself."""
    return [(k, path(model, k)) for k in range(every, train_episodes, every)] + [(train_episodes, model)]


def best(results):
    """The episode whose copy did best: most goals, then fewest collisions, then the latest.

    results: [(episode, summary from run_experiments.summarize), ...]"""
    return max(results, key=lambda item: (item[1]["goal"], -item[1]["collision"], item[0]))[0]
