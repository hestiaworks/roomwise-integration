"""Add the module: one question, whether to copy the old automations (settings live on the page)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, IMPORT_OLD


class RoomwiseConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        await self.async_set_unique_id(DOMAIN)
        if user_input is None:
            return self.async_show_form(step_id="user", data_schema=vol.Schema(
                {vol.Required(IMPORT_OLD, default=False): bool}))
        # Asked once: there is no options flow to change it later.
        return self.async_create_entry(title="Roomwise", data={IMPORT_OLD: bool(user_input[IMPORT_OLD])})
