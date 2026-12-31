import unittest
from types import SimpleNamespace
from unittest.mock import patch

from elite_dangerous_rich_presence import event_processor
from elite_dangerous_rich_presence.event_processor import EventProcessor


class DeathRespawnTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.processor = EventProcessor()
        self.options = SimpleNamespace(**dict.fromkeys((
            'location', 'activity', 'gamemode', 'multicrew_mode',
            'party_size', 'cmdr', 'ship_text', 'power', 'ship_icon',
            'time_elapsed',
        ), True))
        self.enterContext(patch.object(event_processor, 'settings',
                         SimpleNamespace(rich_presence=self.options)))

    async def send(self, name, **fields):
        await self.processor({'event': name, **fields})

    async def enter_game(self, mode='Open', **fields):
        await self.send('LoadGame', Commander='Test', Ship='sidewinder',
                        GameMode=mode, **fields)
        if not fields.get('StartDead'):
            await self.send('Location', StarSystem='Sol', Docked=False)

    async def die(self):
        await self.send('Died')
        await self.send('Music', MusicTrack='MainMenu')

    async def respawn(self):
        await self.send('Resurrect', Option='rebuy', Cost=100, Bankrupt=False)
        await self.send('Location', StarSystem='Sol', Docked=True,
                        StationName='Test Station')
        await self.send('Music', MusicTrack='Combat_Dogfight')
        await self.send('Loadout', Ship='sidewinder')

    async def test_death_respawn_preserves_mode_and_party(self):
        for mode, label, size in [('Open', 'Open', [2, 4]),
                                  ('Group', 'Private', [2, 4]),
                                  ('Solo', 'Solo', [1, 1])]:
            with self.subTest(mode=mode):
                await self.enter_game(mode)
                if mode != 'Solo':
                    await self.send('WingJoin', Others=['Friend'])
                party_id = self.processor.rpc_dict()['party_id']
                await self.die()
                during = self.processor.rpc_dict()
                self.assertEqual(during['state'], f'Rebuy Screen - {label}')
                self.assertEqual(during['party_size'], size)
                await self.respawn()
                rpc = self.processor.rpc_dict()
                self.assertEqual(rpc['state'], f'Docked - {label}')
                self.assertEqual(rpc['party_size'], size)
                self.assertEqual(rpc['party_id'], party_id)
                self.assertIn('CMDR Test', rpc['large_text'])

    async def test_checkbox_values_apply_after_respawn(self):
        await self.enter_game()
        await self.die()
        await self.respawn()
        rpc = self.processor.rpc_dict()
        self.assertEqual(rpc['state'], 'Docked - Open')
        self.assertEqual(rpc['party_size'], [1, 4])
        self.options.gamemode = self.options.party_size = self.options.cmdr = False
        rpc = self.processor.rpc_dict()
        self.assertEqual(rpc['state'], 'Docked')
        self.assertIsNone(rpc['party_size'])
        self.assertIsNone(rpc['party_id'])
        self.assertNotIn('CMDR Test', rpc['large_text'])
        self.options.gamemode = self.options.party_size = self.options.cmdr = True
        rpc = self.processor.rpc_dict()
        self.assertEqual(rpc['state'], 'Docked - Open')
        self.assertEqual(rpc['party_size'], [1, 4])
        self.assertIn('CMDR Test', rpc['large_text'])

    async def test_real_main_menu_after_respawn_still_resets(self):
        await self.enter_game()
        await self.die()
        await self.respawn()
        await self.send('Music', MusicTrack='MainMenu')
        rpc = self.processor.rpc_dict()
        self.assertEqual(rpc['details'], 'Main Menu')
        self.assertIsNone(rpc['party_size'])
        self.assertIsNone(self.processor.cmdr)

    async def test_wing_leave_during_rebuy_is_respected(self):
        await self.enter_game()
        await self.send('WingJoin', Others=['Friend'])
        await self.die()
        await self.send('WingLeave')
        await self.respawn()
        self.assertEqual(self.processor.rpc_dict()['party_size'], [1, 4])

    async def test_multicrew_exit_during_rebuy_is_respected(self):
        await self.enter_game()
        await self.send('JoinACrew', Captain='Friend')
        await self.die()
        self.assertEqual(self.processor.rpc_dict()['party_size'], [2, 4])
        await self.send('QuitACrew')
        await self.respawn()
        self.assertEqual(self.processor.rpc_dict()['state'], 'Docked - Open')
        self.assertEqual(self.processor.rpc_dict()['party_size'], [1, 4])

    async def test_respawn_before_location_update(self):
        await self.enter_game()
        await self.die()
        await self.send('Music', MusicTrack='MainMenu')
        await self.send('Resurrect', Option='rebuy', Cost=100, Bankrupt=False)
        self.assertEqual(self.processor.rpc_dict()['state'], 'Respawning - Open')
        self.assertEqual(self.processor.rpc_dict()['party_size'], [1, 4])

    async def test_new_session_clears_rebuy(self):
        await self.enter_game()
        await self.die()
        await self.enter_game('Solo')
        self.assertEqual(self.processor.rpc_dict()['party_size'], [1, 1])
        await self.send('Music', MusicTrack='MainMenu')
        self.assertIsNone(self.processor.rpc_dict()['party_size'])

    async def test_shutdown_clears_rebuy(self):
        await self.enter_game()
        await self.die()
        await self.send('Shutdown', timestamp='2026-12-31T00:00:00Z')
        self.assertIsNone(self.processor.rpc_dict()['party_size'])
        await self.enter_game('Solo')
        await self.send('Music', MusicTrack='MainMenu')
        self.assertIsNone(self.processor.rpc_dict()['party_size'])

    async def test_start_dead_load_game(self):
        await self.enter_game('Group', StartDead=True)
        await self.send('Music', MusicTrack='MainMenu')
        await self.respawn()
        self.assertEqual(self.processor.rpc_dict()['state'], 'Docked - Private')


if __name__ == '__main__':
    unittest.main()
