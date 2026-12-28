"""One local MQTT prefix per Reachy."""
import re
import voluptuous as vol
from homeassistant import config_entries
from .const import DOMAIN


class ReachyFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            prefix = user_input["prefix"].strip()
            if re.fullmatch(r"[a-z0-9_]{1,48}", prefix):
                await self.async_set_unique_id(prefix)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Reachy Mini · " + prefix, data={"prefix":prefix})
            errors["prefix"] = "invalid_prefix"
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required("prefix",default="reachy"):str}),
            errors=errors,
        )
