from sekoia_automation.module import Module

from idruide_modules import (
    ClearTag,
    DisableLostMode,
    EnableLostMode,
    IdruideAccountValidator,
    LocateDevice,
    LockDevice,
    RebootDevice,
    RemoveApp,
    RemoveUser,
    ResetPasscode,
    RingDevice,
    SetTag,
    ShutdownDevice,
    SyncPolicy,
    WipeDevice,
)

if __name__ == "__main__":
    module = Module()
    module.register(LockDevice, "device_lock")
    module.register(RebootDevice, "device_reboot")
    module.register(SyncPolicy, "device_sync_policy")
    module.register(LocateDevice, "device_locate")
    module.register(RingDevice, "device_ring")
    module.register(EnableLostMode, "device_lost_mode_on")
    module.register(DisableLostMode, "device_lost_mode_off")
    module.register(RemoveApp, "device_remove_app")
    module.register(ResetPasscode, "device_reset_passcode")
    module.register(ShutdownDevice, "device_shutdown")
    module.register(RemoveUser, "device_remove_user")
    module.register(WipeDevice, "device_wipe")
    module.register(SetTag, "set_tag")
    module.register(ClearTag, "clear_tag")
    module.register_account_validator(IdruideAccountValidator)
    module.run()
