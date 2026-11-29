from services.catalog.app.repositories.health import DatabaseHealthRepository


class HealthService:
    def __init__(self, database: DatabaseHealthRepository) -> None:
        self.database = database

    def database_is_available(self) -> bool:
        return self.database.is_available()
