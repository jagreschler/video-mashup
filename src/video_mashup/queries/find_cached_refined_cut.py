from video_mashup.value_objects.refined_cut import RefinedCut


class FindCachedRefinedCut:
    def call(self, *, refined_cuts, path_a: str, path_b: str, time_a: float, time_b: float):
        if refined_cuts is None:
            return None
        found = refined_cuts.get((path_a, path_b, round(time_a, 3), round(time_b, 3)))
        if found is not None:
            return found
        reverse = refined_cuts.get((path_b, path_a, round(time_b, 3), round(time_a, 3)))
        if reverse is None:
            return None
        swapped = RefinedCut(
            path_a=path_a, path_b=path_b, coarse_out=reverse.coarse_in, coarse_in=reverse.coarse_out,
            refined_out=reverse.refined_in, refined_in=reverse.refined_out, similarity=reverse.similarity,
        )
        return swapped
