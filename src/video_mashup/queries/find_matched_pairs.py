class FindMatchedPairs:
    def call(self, *, shots):
        pairs = []
        index = 0
        while index < len(shots) - 1:
            shot = shots[index]
            following = shots[index + 1]
            index = index + 1
            if shot.recap is True or following.recap is True:
                continue
            transition = shot.transition_out
            if transition is None:
                continue
            matched = transition.type == "match"
            if matched is False:
                continue
            if shot.video_path == following.video_path:
                continue
            ordered = tuple(sorted((shot.video_path, following.video_path)))
            pairs.append(ordered)
        return tuple(pairs)
