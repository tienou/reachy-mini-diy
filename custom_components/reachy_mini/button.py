from homeassistant.components.button import ButtonEntity
from . import ReachyEntity


class Command(ReachyEntity, ButtonEntity):
    @property
    def available(self):
        return super().available and self.link.state.context("commandes") is True

    async def async_press(self):
        await self.link.send("commande",self.key)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Command(entry.runtime_data,"REVEIL","Réveiller"),
                        Command(entry.runtime_data,"DODO","Faire dodo")])
