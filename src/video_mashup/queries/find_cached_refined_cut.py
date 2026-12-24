class FindCachedRefinedCut:
    def call(self, *, refined_cuts, path_a: str, path_b: str, time_a: float, time_b: float):
        if refined_cuts is None:
            return None
        found = refined_cuts.get((path_a, path_b, round(time_a, 3), round(time_b, 3)))
        if found is not None:
            return found
        reverse = refined_cuts.get((path_b, path_a, round(time_b, 3), round(time_a, 3)))
        return reverse
