class AgentBase:
    name = "agent"

    @property
    def agent_name(self) -> str:
        return self.name