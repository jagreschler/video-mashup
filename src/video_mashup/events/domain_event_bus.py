class DomainEventBus:
    def __init__(self) -> None:
        self._handlers: dict[str, list] = {}

    def subscribe(self, *, event_name: str, handler) -> None:
        current = self._handlers.get(event_name)
        if current is None:
            current = []
            self._handlers[event_name] = current
        current.append(handler)

    def publish(self, *, event) -> None:
        handlers = self._handlers.get(event.event_name)
        if handlers is None:
            return
        for handler in handlers:
            handler.call(event=event)
