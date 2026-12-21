"""RGB control logic. CircuitPython and host tests use the same report bytes."""
BANKS = ('STREAM', 'EDIT', 'STUDIO')
MEDIA = {'Prev Track':0xb6,'Next Track':0xb5,'Play/Pause':0xcd,
         'Volume Up':0xe9,'Volume Down':0xea,'Mute':0xe2,'Stop':0xb7}


# Keep full action names for editing and use readable labels on the 10-character OLED.
SHORT_TITLES = {
    'TOGGLE CAMERA':'CAMERA', 'SHOW SCREEN':'SCREEN', 'START RECORDING':'RECORD',
    'START STREAM':'GO LIVE', 'BREAK SCENE':'BREAK', 'STOP STREAM':'END STREAM',
    'PREVIOUS TRACK':'PREV TRACK', 'PLAY OR PAUSE':'PLAY/PAUSE', 'PAUSE RECORDING':'PAUSE REC',
    'SET IN POINT':'SET IN', 'SET OUT POINT':'SET OUT', 'RIPPLE DELETE':'RIPPLE DEL',
    'SAVE PROJECT':'SAVE', 'PREVIOUS CUT':'PREV CUT', 'PLAY TIMELINE':'PLAY',
    'BYPASS EFFECTS':'BYPASS FX', 'RECORD TAKE':'REC TAKE', 'SAVE SESSION':'SAVE',
    'INPUT THREE':'INPUT 3', 'LOOP REGION':'LOOP', 'DROP MARKER':'MARKER',
}


def report(name):
    if name in MEDIA:
        return (12, bytes((MEDIA[name],0)))
    shift = name.startswith('Shift ')
    key = name[6:] if shift else name
    if key.startswith('F') and key[1:].isdigit() and 1 <= int(key[1:]) <= 24:
        n = int(key[1:])
        code = (0x39 if n <= 12 else 0x5b) + n
    elif key.startswith('Numpad ') and len(key)==8 and key[-1].isdigit():
        code = 0x58 + (int(key[-1]) or 10)
    else:
        raise ValueError('Unknown shortcut ' + name)
    return (1,bytes((2 if shift else 0,0,code,0,0,0,0,0)))


def validate(profiles):
    if len(profiles)!=3 or any(len(p)!=15 for p in profiles):
        raise ValueError('Expected three banks of fifteen keys')
    for p in profiles:
        for row in p:
            report(row['send'])
            if not isinstance(row['action'],str):
                raise ValueError('Invalid title')
    return profiles


class Controls:
    def __init__(self, profiles, emit, macro=None):
        self.profiles = validate(profiles)
        self.emit = emit
        self.macro = emit if macro is None else macro
        self.bank = 0
        self.locked = False
        self.title = BANKS[0]
        self.until = 0

    def message(self, title, now):
        title = title.upper()
        self.title = SHORT_TITLES.get(title, title)[:10] or BANKS[self.bank]
        self.until = now + 2700

    def display(self, now):
        return (self.bank, self.title if now < self.until else BANKS[self.bank])

    def press(self, index, now):
        row = self.profiles[self.bank][index]
        self.macro(*report(row['send']))
        self.message(row['action'] or row['send'], now)

    def guard(self, now):
        self.locked = not self.locked
        self.message('BANK LOCK' if self.locked else 'UNLOCKED',now)

    def select(self,index,now):
        if not 0<=index<3:raise ValueError('Invalid bank')
        if self.locked:
            self.message('BANK LOCK',now)
            return False
        self.bank=index
        self.until=0
        return True

    def volume(self,steps,pressed,now):
        if pressed:
            self.emit(*report('Mute'))
            self.message('Mute', now)
        elif steps:
            key = 'Volume Up' if steps > 0 else 'Volume Down'
            for _ in range(min(4,abs(steps))):
                self.emit(*report(key))
            self.message('VOL UP' if steps > 0 else 'VOL DOWN',now)
