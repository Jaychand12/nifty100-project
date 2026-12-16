
from locust import HttpUser, task, between


class N100APIUser(HttpUser):
    wait_time = between(1, 3)

    @task(3)
    def get_companies(self):
        self.client.get("/api/v1/companies")

    @task(2)
    def get_health(self):
        self.client.get("/health")

    @task(2)
    def get_screener_presets(self):
        self.client.get("/api/v1/screener/presets")

    @task(1)
    def get_market_cap(self):
        self.client.get("/api/v1/market-cap")

    @task(1)
    def get_sectors(self):
        self.client.get("/api/v1/sectors")
