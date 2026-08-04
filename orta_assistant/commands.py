"""
ORTA Assistant - Task / System Commands
Yahan wo sab kaam hain jo ORTA seedha PC par kar sakta hai:
YouTube kholna, PC shutdown/restart karna, website kholna, "kon hai" search, etc.
"""

import glob
import os
import platform
import shutil
import subprocess
import urllib.parse
import webbrowser
from datetime import datetime

import wikipedia

from logger_setup import get_logger

log = get_logger(__name__)

# Common folders jahan file/folder search ki jaati hai (search fast aur safe rehne
# ke liye poore C: drive ki bajaye sirf inhi jagah dhoonda jata hai)
_SEARCH_ROOTS = [
    os.path.join(os.path.expanduser("~"), "Desktop"),
    os.path.join(os.path.expanduser("~"), "Documents"),
    os.path.join(os.path.expanduser("~"), "Downloads"),
    os.path.join(os.path.expanduser("~"), "Pictures"),
]

# Common app names -> Windows executable/process name (taskkill ke liye)
_APP_PROCESS_MAP = {
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",
    "notepad": "notepad.exe",
    "calculator": "CalculatorApp.exe",
    "calc": "CalculatorApp.exe",
    "word": "WINWORD.EXE",
    "excel": "EXCEL.EXE",
    "powerpoint": "POWERPNT.EXE",
    "vscode": "Code.exe",
    "vs code": "Code.exe",
    "code": "Code.exe",
    "spotify": "Spotify.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "terminal": "cmd.exe",
    "task manager": "Taskmgr.exe",
    "discord": "Discord.exe",
    "steam": "steam.exe",
    "whatsapp": "WhatsApp.exe",
    "telegram": "Telegram.exe",
    "brave": "brave.exe",
    "opera": "opera.exe",
}


def _resolve_path(name_or_path: str) -> str:
    """REFACTOR: yeh helper woh duplicate logic replace karta hai jo pehle
    search_files/open_path/delete_path/rename_path mein 4 alag jagah copy-paste
    thi. Agar diya gaya path directly exist karta hai to wahi return karta hai,
    warna _SEARCH_ROOTS mein naam se dhoondh kar pehla match deta hai. Kuch na
    mile to original string wapas deta hai (caller phir os.path.exists check
    karega)."""
    target = (name_or_path or "").strip()
    if not target:
        return target
    if os.path.exists(target):
        return target
    for root in _SEARCH_ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            for entry in dirnames + filenames:
                if target.lower() in entry.lower():
                    return os.path.join(dirpath, entry)
    return target


def _is_safe_path(path: str) -> bool:
    """SECURITY FIX: pehle delete_path/rename_path kisi bhi existing absolute
    path par kaam kar dete thay - agar speech recognition kabhi ghalti se
    koi system path (jaise C:\\Windows) bana deta, to woh Recycle Bin mein
    bina kisi rok-tok ke chala jata. Ab hum sirf un paths par destructive
    action allow karte hain jo user ki apni home directory ke andar hon,
    aur kuch known-dangerous system folders ko explicitly block karte hain."""
    try:
        home = os.path.realpath(os.path.expanduser("~"))
        real = os.path.realpath(path)
    except Exception:
        return False

    dangerous = {
        os.path.realpath(os.environ.get("WINDIR", "C:\\Windows")),
        os.path.realpath("/"),
        os.path.realpath("/etc"),
        os.path.realpath("/bin"),
        os.path.realpath("/usr"),
        os.path.realpath("/System"),
    }
    for d in dangerous:
        if real == d or real.startswith(d + os.sep):
            return False

    return real == home or real.startswith(home + os.sep)


def open_youtube(query: str) -> str:
    query = (query or "").strip()
    if not query:
        webbrowser.open("https://www.youtube.com")
        return "YouTube khol raha hoon."
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
    webbrowser.open(url)
    return f"YouTube per '{query}' search kar raha hoon."


def google_search(query: str) -> str:
    query = (query or "").strip()
    if not query:
        webbrowser.open("https://www.google.com")
        return "Google khol raha hoon."
    url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
    webbrowser.open(url)
    return f"Google per '{query}' search kar raha hoon."


def google_image_search(query: str) -> str:
    query = (query or "").strip()
    if not query:
        return "Kis cheez ki images dikhaoun, sir?"
    url = "https://www.google.com/search?tbm=isch&q=" + urllib.parse.quote(query)
    webbrowser.open(url)
    return f"'{query}' ki images Google per dikha raha hoon."


def open_maps(query: str) -> str:
    query = (query or "").strip()
    if not query:
        webbrowser.open("https://www.google.com/maps")
        return "Google Maps khol raha hoon."
    url = "https://www.google.com/maps/search/" + urllib.parse.quote(query)
    webbrowser.open(url)
    return f"Google Maps par '{query}' dikha raha hoon."


def open_website(name_or_url: str) -> str:
    url = name_or_url.strip()
    if not url.startswith("http"):
        url = "https://" + url
    webbrowser.open(url)
    return f"{name_or_url} khol raha hoon, sir."


# SECURITY FIX: shutdown/restart pehle EK hi (potentially misheard) command
# par turant execute ho jaate thay. Ab pehli baar sirf confirmation maanga
# jaata hai; asal shutdown/restart sirf tab hota hai jab user dobara
# "confirm"/"haan"/"yes" kahe (dekhein main.py mein pending-confirmation flow).
_pending_confirmation = {"action": None, "callable": None}


def request_shutdown_confirmation() -> str:
    _pending_confirmation["action"] = "shutdown"
    _pending_confirmation["callable"] = None
    return "Sir, kya aap waqai system shutdown karna chahte hain? Confirm karne ke liye 'Orta, confirm' boliye."


def request_restart_confirmation() -> str:
    _pending_confirmation["action"] = "restart"
    _pending_confirmation["callable"] = None
    return "Sir, kya aap waqai system restart karna chahte hain? Confirm karne ke liye 'Orta, confirm' boliye."


def request_confirmation(action_name: str, action_callable, prompt: str) -> str:
    """PHASE 2: generic version of request_shutdown/restart_confirmation
    used by tool_router.py for any other destructive intent (delete a
    file, empty the recycle bin, sign out, ...). Stores a zero-arg
    callable that confirm_pending_action() will invoke once the user
    confirms. Reuses the exact same _pending_confirmation slot so ONLY
    ONE destructive action can ever be pending at a time, same safety
    guarantee as before."""
    _pending_confirmation["action"] = action_name
    _pending_confirmation["callable"] = action_callable
    return prompt


def confirm_pending_action():
    """Pehle se maanga gaya shutdown/restart (ya koi generic pending
    action) confirm hone par asal action perform karta hai. Kuch pending
    na ho to None return karta hai."""
    action = _pending_confirmation.get("action")
    if action is None:
        return None
    callable_fn = _pending_confirmation.get("callable")
    _pending_confirmation["action"] = None
    _pending_confirmation["callable"] = None
    if action == "shutdown":
        return shutdown_pc()
    if action == "restart":
        return restart_pc()
    if callable_fn is not None:
        try:
            return callable_fn()
        except Exception as e:
            return f"Maazrat, action perform nahi kar saka: {e}"
    return None


def cancel_pending_action() -> bool:
    had_pending = _pending_confirmation.get("action") is not None
    _pending_confirmation["action"] = None
    _pending_confirmation["callable"] = None
    return had_pending


def shutdown_pc(delay_sec: int = 5) -> str:
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.run(["shutdown", "/s", "/t", str(delay_sec)], check=False)
        elif system == "Darwin":
            subprocess.run(["sudo", "shutdown", "-h", f"+{max(1, delay_sec // 60)}"], check=False)
        else:
            subprocess.run(["shutdown", "-h", f"+{max(1, delay_sec // 60)}"], check=False)
        return f"System {delay_sec} second mein shutdown ho raha hai, sir."
    except Exception as e:
        return f"Shutdown nahi kar saka, error: {e}"


def cancel_shutdown() -> str:
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.run(["shutdown", "/a"], check=False)
        else:
            subprocess.run(["shutdown", "-c"], check=False)
        return "Shutdown cancel kar diya gaya hai."
    except Exception as e:
        return f"Cancel nahi kar saka: {e}"


def restart_pc() -> str:
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
        else:
            subprocess.run(["sudo", "shutdown", "-r", "now"], check=False)
        return "System restart ho raha hai, sir."
    except Exception as e:
        return f"Restart nahi kar saka: {e}"


def who_is(name: str):
    """Wikipedia se short summary laata hai. Fail ho to None return karta hai
    taake caller Groq LLM se fallback answer le sake."""
    name = (name or "").strip()
    if not name:
        return "Kis ke baray mein bataoon, sir?"
    try:
        wikipedia.set_lang("en")
        summary = wikipedia.summary(name, sentences=2, auto_suggest=True, redirect=True)
        return summary
    except wikipedia.exceptions.DisambiguationError as e:
        options = ", ".join(e.options[:5])
        return f"'{name}' ke kai matlab mil rahe hain: {options}. Zara specific bataiye."
    except Exception:
        return None


def open_local_app(app_name: str) -> str:
    """Common apps kholta hai (best-effort, OS ke hisaab se)."""
    app_name = app_name.lower().strip()
    system = platform.system()
    try:
        if system == "Windows":
            # BUG FIX: os.startfile(exe_name) sirf tab kaam karta tha jab exe
            # PATH mein already ho, jo zyada tar installed apps ke liye sach
            # nahi hota (e.g. Spotify.exe). Windows ka "start" shell verb App
            # Paths registry aur Start Menu shortcuts dono resolve karta hai,
            # is liye pehle usay try karte hain aur startfile ko sirf simple
            # built-in commands (notepad, calc, cmd) ke liye fallback rakha hai.
            target = _APP_PROCESS_MAP.get(app_name, app_name)
            result = subprocess.run(
                ["cmd", "/c", "start", "", target],
                check=False, capture_output=True, text=True,
            )
            if result.returncode != 0:
                os.startfile(target)
        elif system == "Darwin":
            subprocess.run(["open", "-a", app_name], check=False)
        else:
            subprocess.run([app_name], check=False)
        return f"{app_name} khol raha hoon."
    except Exception as e:
        return f"Maazrat, '{app_name}' nahi khul saka: {e}"


def close_app(app_name: str) -> str:
    """Kisi running app ko band karta hai (Windows: taskkill, Mac/Linux: pkill)."""
    app_name = app_name.lower().strip()
    system = platform.system()
    process = _APP_PROCESS_MAP.get(app_name, app_name if app_name.endswith(".exe") else f"{app_name}.exe")
    try:
        if system == "Windows":
            result = subprocess.run(
                ["taskkill", "/IM", process, "/F"],
                check=False, capture_output=True, text=True,
            )
            if result.returncode == 0:
                return f"{app_name} band kar diya, sir."
            return f"{app_name} chal hi nahi raha tha, ya band nahi ho saka."
        else:
            subprocess.run(["pkill", "-i", app_name], check=False)
            return f"{app_name} band karne ki koshish ki, sir."
    except Exception as e:
        return f"Maazrat, '{app_name}' band nahi kar saka: {e}"


# ============================================================
#  FILE / FOLDER CONTROL
# ============================================================

def search_files(name: str, max_results: int = 8) -> str:
    """Desktop/Documents/Downloads/Pictures mein file ya folder dhoondta hai."""
    name = (name or "").strip()
    if not name:
        return "Kya dhoondna hai, sir? Naam bataiye."
    matches = []
    for root in _SEARCH_ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            for entry in dirnames + filenames:
                if name.lower() in entry.lower():
                    matches.append(os.path.join(dirpath, entry))
                    if len(matches) >= max_results:
                        break
            if len(matches) >= max_results:
                break
        if len(matches) >= max_results:
            break

    if not matches:
        return f"'{name}' naam ki koi file ya folder nahi mili, sir."

    listing = "\n".join(f"- {m}" for m in matches)
    return f"'{name}' se milti {len(matches)} cheezein mili hain, sir:\n{listing}"


def open_path(name_or_path: str) -> str:
    """File ya folder ko naam se dhoondh kar (ya poore path se) kholta hai."""
    target = (name_or_path or "").strip()
    if not target:
        return "Kya kholna hai, sir?"

    path = _resolve_path(target)

    if not os.path.exists(path):
        return f"'{target}' naam ki koi file ya folder nahi mili, sir."

    try:
        system = platform.system()
        if system == "Windows":
            os.startfile(path)
        elif system == "Darwin":
            subprocess.run(["open", path], check=False)
        else:
            subprocess.run(["xdg-open", path], check=False)
        return f"'{os.path.basename(path)}' khol raha hoon, sir."
    except Exception as e:
        return f"Maazrat, khol nahi saka: {e}"


def delete_path(name_or_path: str) -> str:
    """File/folder ko permanently delete karne ki bajaye Recycle Bin/Trash mein bhejta hai (safe)."""
    target = (name_or_path or "").strip()
    if not target:
        return "Kya delete karna hai, sir?"

    path = _resolve_path(target)

    if not os.path.exists(path):
        return f"'{target}' naam ki koi file ya folder nahi mili, sir."

    # SECURITY FIX: destructive action ko sirf user ki apni home directory
    # tak mehdood rakhte hain, taake koi galat-samajhi wala system path
    # accidentally delete na ho jaye (dekhein _is_safe_path docstring).
    if not _is_safe_path(path):
        log.warning("Blocked unsafe delete attempt on path: %s", path)
        return (
            f"Maazrat sir, '{os.path.basename(path)}' ko delete nahi kar sakta - "
            f"yeh aapki home directory se bahar / system se related lag raha hai. "
            f"Safety ke liye is tarah ke paths ORTA khud delete nahi karta."
        )

    try:
        from send2trash import send2trash
        send2trash(path)
        return f"'{os.path.basename(path)}' Recycle Bin mein bhej diya, sir (permanent delete nahi hua)."
    except ImportError:
        return "send2trash package install nahi hai. 'pip install send2trash' chalayein."
    except Exception as e:
        return f"Maazrat, delete nahi kar saka: {e}"


def rename_path(old_name: str, new_name: str) -> str:
    """File/folder ka naam badalta hai."""
    old_name = (old_name or "").strip()
    new_name = (new_name or "").strip()
    if not old_name or not new_name:
        return "Purana aur naya naam dono bataiye, sir."

    path = _resolve_path(old_name)

    if not os.path.exists(path):
        return f"'{old_name}' naam ki koi file ya folder nahi mili, sir."

    if not _is_safe_path(path):
        log.warning("Blocked unsafe rename attempt on path: %s", path)
        return (
            f"Maazrat sir, '{os.path.basename(path)}' ka naam is location par "
            f"nahi badal sakta - yeh home directory se bahar lag raha hai."
        )

    try:
        new_path = os.path.join(os.path.dirname(path), new_name)
        os.rename(path, new_path)
        return f"'{os.path.basename(path)}' ka naam badal kar '{new_name}' kar diya, sir."
    except Exception as e:
        return f"Maazrat, naam nahi badal saka: {e}"


def open_folder_at(path: str = None) -> str:
    """File Explorer/Finder ko kisi folder par khol deta hai (default: home directory)."""
    path = (path or os.path.expanduser("~")).strip()
    return open_path(path)


# ============================================================
#  VOLUME CONTROL
# ============================================================

def _get_volume_interface():
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(interface, POINTER(IAudioEndpointVolume))


def set_volume(percent: int) -> str:
    """Volume ko 0-100 ke beech set karta hai (Windows only)."""
    if platform.system() != "Windows":
        return "Maazrat, volume control filhaal sirf Windows par support hai."
    percent = max(0, min(100, int(percent)))
    try:
        volume = _get_volume_interface()
        volume.SetMasterVolumeLevelScalar(percent / 100.0, None)
        return f"Volume {percent}% par set kar diya, sir."
    except Exception as e:
        return f"Volume set nahi kar saka ('pip install pycaw comtypes' zaroori hai): {e}"


def change_volume(delta_percent: int) -> str:
    """Volume ko current level se +/- karta hai."""
    if platform.system() != "Windows":
        return "Maazrat, volume control filhaal sirf Windows par support hai."
    try:
        volume = _get_volume_interface()
        current = volume.GetMasterVolumeLevelScalar()
        new_level = max(0.0, min(1.0, current + delta_percent / 100.0))
        volume.SetMasterVolumeLevelScalar(new_level, None)
        return f"Volume {'barha' if delta_percent > 0 else 'kam'} diya, ab {round(new_level * 100)}% hai, sir."
    except Exception as e:
        return f"Volume change nahi kar saka: {e}"


def mute_volume(mute: bool = True) -> str:
    if platform.system() != "Windows":
        return "Maazrat, volume control filhaal sirf Windows par support hai."
    try:
        volume = _get_volume_interface()
        volume.SetMute(1 if mute else 0, None)
        return "Volume mute kar diya, sir." if mute else "Volume unmute kar diya, sir."
    except Exception as e:
        return f"Mute/unmute nahi kar saka: {e}"


# ============================================================
#  BRIGHTNESS CONTROL
# ============================================================

def set_brightness(percent: int) -> str:
    percent = max(0, min(100, int(percent)))
    try:
        import screen_brightness_control as sbc
        sbc.set_brightness(percent)
        return f"Screen brightness {percent}% par set kar di, sir."
    except ImportError:
        return "'pip install screen-brightness-control' zaroori hai."
    except Exception as e:
        return f"Brightness set nahi kar saka (laptop/monitor support nahi karta ho sakta hai): {e}"


def change_brightness(delta_percent: int) -> str:
    try:
        import screen_brightness_control as sbc
        current = sbc.get_brightness()[0]
        new_level = max(0, min(100, current + delta_percent))
        sbc.set_brightness(new_level)
        return f"Brightness {'barha' if delta_percent > 0 else 'kam'} di, ab {new_level}% hai, sir."
    except ImportError:
        return "'pip install screen-brightness-control' zaroori hai."
    except Exception as e:
        return f"Brightness change nahi kar saka: {e}"


# ============================================================
#  WIFI / BLUETOOTH CONTROL (Windows, best-effort, admin ho sakta hai zaroori)
# ============================================================

def wifi_toggle(enable: bool) -> str:
    system = platform.system()
    try:
        if system == "Windows":
            state = "enabled" if enable else "disabled"
            subprocess.run(
                ["netsh", "interface", "set", "interface", "Wi-Fi", state],
                check=False, capture_output=True, text=True,
            )
            return f"WiFi {'on' if enable else 'off'} karne ki koshish ki, sir " \
                   f"(agar kaam na kare to Admin/Terminal ke tor par chalana zaroori ho sakta hai)."
        elif system == "Darwin":
            subprocess.run(["networksetup", "-setairportpower", "en0", "on" if enable else "off"], check=False)
            return f"WiFi {'on' if enable else 'off'} kar diya, sir."
        else:
            subprocess.run(["nmcli", "radio", "wifi", "on" if enable else "off"], check=False)
            return f"WiFi {'on' if enable else 'off'} kar diya, sir."
    except Exception as e:
        return f"WiFi toggle nahi kar saka: {e}"


def bluetooth_toggle(enable: bool) -> str:
    """Best-effort Bluetooth toggle. Windows par admin rights aur exact device
    naam zaroori ho sakta hai, is liye yeh guaranteed nahi hai."""
    system = platform.system()
    try:
        if system == "Windows":
            ps_state = "Enable" if enable else "Disable"
            cmd = (
                "Get-PnpDevice | Where-Object {$_.FriendlyName -like '*Bluetooth*' "
                f"-and $_.Class -eq 'Bluetooth'}} | {ps_state}-PnpDevice -Confirm:$false"
            )
            subprocess.run(["powershell", "-Command", cmd], check=False, capture_output=True, text=True)
            return f"Bluetooth {'on' if enable else 'off'} karne ki koshish ki, sir " \
                   f"(is ke liye Administrator rights zaroori hain)."
        elif system == "Darwin":
            subprocess.run(["blueutil", "-p", "1" if enable else "0"], check=False)
            return f"Bluetooth {'on' if enable else 'off'} kar diya, sir (blueutil install hona chahiye)."
        else:
            subprocess.run(["bluetoothctl", "power", "on" if enable else "off"], check=False)
            return f"Bluetooth {'on' if enable else 'off'} kar diya, sir."
    except Exception as e:
        return f"Bluetooth toggle nahi kar saka: {e}"


# ============================================================
#  SCREENSHOT / CLIPBOARD
# ============================================================

def take_screenshot() -> str:
    try:
        import pyautogui
        folder = os.path.join(os.path.expanduser("~"), "Pictures", "ORTA_Screenshots")
        os.makedirs(folder, exist_ok=True)
        filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path = os.path.join(folder, filename)
        pyautogui.screenshot().save(path)
        return f"Screenshot le liya aur yahan save kar diya: {path}"
    except ImportError:
        return "'pip install pyautogui' zaroori hai screenshot ke liye."
    except Exception as e:
        return f"Screenshot nahi le saka: {e}"


def copy_to_clipboard(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return "Kya copy karna hai, sir?"
    try:
        import pyperclip
        pyperclip.copy(text)
        return "Clipboard mein copy kar diya, sir."
    except ImportError:
        return "'pip install pyperclip' zaroori hai."
    except Exception as e:
        return f"Copy nahi kar saka: {e}"


def read_clipboard() -> str:
    try:
        import pyperclip
        content = pyperclip.paste()
        if not content:
            return "Clipboard filhaal khaali hai, sir."
        return f"Clipboard mein yeh hai: {content}"
    except ImportError:
        return "'pip install pyperclip' zaroori hai."
    except Exception as e:
        return f"Clipboard read nahi kar saka: {e}"


# ============================================================
#  POWER STATE / BATTERY
# ============================================================

def lock_pc() -> str:
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
        elif system == "Darwin":
            subprocess.run(["pmset", "displaysleepnow"], check=False)
        else:
            subprocess.run(["xdg-screensaver", "lock"], check=False)
        return "System lock kar diya, sir."
    except Exception as e:
        return f"Lock nahi kar saka: {e}"


def sleep_pc() -> str:
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.run(
                ["rundll32.exe", "powrprof.dll,SetSuspendState", "0", "1", "0"], check=False
            )
        elif system == "Darwin":
            subprocess.run(["pmset", "sleepnow"], check=False)
        else:
            subprocess.run(["systemctl", "suspend"], check=False)
        return "System sleep mode mein bhej raha hoon, sir."
    except Exception as e:
        return f"Sleep nahi kar saka: {e}"


def empty_recycle_bin() -> str:
    system = platform.system()
    try:
        if system == "Windows":
            import winshell
            winshell.recycle_bin().empty(confirm=False, show_progress=False, sound=False)
            return "Recycle Bin khali kar diya, sir."
        else:
            return "Yeh feature filhaal sirf Windows par support hai."
    except ImportError:
        return "'pip install winshell pywin32' zaroori hai."
    except Exception as e:
        return f"Recycle Bin khali nahi kar saka: {e}"


# ============================================================
#  PHASE 2: LOGOUT + SYSTEM TOOL / FOLDER SHORTCUTS
# ============================================================

def logout_user() -> str:
    """Signs the current user out (destructive-ish, routed through the
    generic confirmation flow by tool_router.py)."""
    system = platform.system()
    try:
        if system == "Windows":
            subprocess.run(["shutdown", "/l"], check=False)
        elif system == "Darwin":
            subprocess.run(
                ["osascript", "-e",
                 'tell application "System Events" to log out'], check=False,
            )
        else:
            subprocess.run(["gnome-session-quit", "--logout", "--no-prompt"], check=False)
        return "Aapko sign out kar raha hoon, sir."
    except Exception as e:
        return f"Sign out nahi kar saka: {e}"


# Windows built-in tool/folder shortcuts. Each entry is either a plain
# executable name resolvable via `start`, or (system_call, args) - kept
# as a dict of callables so Control Panel/Settings/Registry, which need
# special invocation, all go through the same open_system_tool() entry
# point that intent_engine's "open_system_tool" intent routes to.
def _open_windows_shell(target: str) -> bool:
    result = subprocess.run(
        ["cmd", "/c", "start", "", target], check=False, capture_output=True, text=True,
    )
    return result.returncode == 0


_SYSTEM_TOOL_ALIASES = {
    "task manager": "taskmgr",
    "control panel": "control",
    "settings": "ms-settings:",
    "device manager": "devmgmt.msc",
    "registry": "regedit",
    "regedit": "regedit",
    "command prompt": "cmd",
    "cmd": "cmd",
    "powershell": "powershell",
    "file explorer": "explorer",
    "explorer": "explorer",
}

_SYSTEM_FOLDER_ALIASES = {
    "downloads": "Downloads",
    "downloads folder": "Downloads",
    "documents": "Documents",
    "documents folder": "Documents",
    "desktop": "Desktop",
    "desktop folder": "Desktop",
}


def open_system_tool(name: str) -> str:
    """Opens a built-in Windows tool (Task Manager, Control Panel,
    Settings, Device Manager, Registry Editor, CMD, PowerShell, File
    Explorer) or a well-known user folder (Downloads/Documents/Desktop).
    Best-effort on Mac/Linux where these don't map 1:1."""
    key = (name or "").lower().strip()
    system = platform.system()

    for alias, folder_name in _SYSTEM_FOLDER_ALIASES.items():
        if alias in key:
            path = os.path.join(os.path.expanduser("~"), folder_name)
            return open_path(path)

    if system != "Windows":
        return ("Maazrat sir, yeh built-in tool filhaal sirf Windows par support hai. "
                "Aap chahein to mujhse woh app naam se kholne ko bol sakte hain.")

    for alias, target in _SYSTEM_TOOL_ALIASES.items():
        if alias in key:
            try:
                if target.startswith("ms-settings"):
                    os.startfile(target)
                elif target.endswith(".msc"):
                    subprocess.run(["mmc", target], check=False)
                else:
                    ok = _open_windows_shell(target)
                    if not ok:
                        os.startfile(target)
                return f"{name} khol raha hoon, sir."
            except Exception as e:
                return f"Maazrat, '{name}' nahi khul saka: {e}"

    return f"Maazrat sir, '{name}' ko main pehchan nahi saka."


def get_time() -> str:
    now = datetime.now()
    return f"Abhi time hai: {now.strftime('%I:%M %p')}"


def get_date() -> str:
    now = datetime.now()
    return f"Aaj ki date hai: {now.strftime('%A, %d %B %Y')}"


def battery_status() -> str:
    try:
        import psutil
        battery = psutil.sensors_battery()
        if battery is None:
            return "Battery info nahi mil saki (ho sakta hai yeh desktop PC ho)."
        plugged = "charging par lagi hui hai" if battery.power_plugged else "charging par nahi hai"
        return f"Battery {battery.percent}% hai aur {plugged}, sir."
    except ImportError:
        return "'pip install psutil' zaroori hai."
    except Exception as e:
        return f"Battery status nahi mil saka: {e}"


# ----------------------------------------------------------------------
# Extra device-control features
#
# NOTE ON SCOPE: none of these ever read or expose saved passwords,
# browser-stored credentials, or account login details - that's an
# infostealer-style capability and deliberately isn't part of this
# assistant. They report harmless, non-secret device state (running
# apps, network name/IP, installed programs) instead.
# ----------------------------------------------------------------------

def list_running_processes(max_results: int = 15) -> str:
    """Lists the top user-facing running processes by RAM use (no
    credentials/window-content, just process name + memory)."""
    try:
        import psutil
    except ImportError:
        return "'pip install psutil' zaroori hai."

    procs = []
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            info = p.info
            name = (info.get("name") or "").strip()
            if not name:
                continue
            mem = info["memory_info"].rss if info.get("memory_info") else 0
            procs.append((name, mem))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not procs:
        return "Koi process list nahi ho saki, sir."

    procs.sort(key=lambda x: x[1], reverse=True)
    seen = set()
    lines = ["Sabse zyada RAM use karne wale programs:"]
    count = 0
    for name, mem in procs:
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        lines.append(f"- {name}: {round(mem / (1024**2), 1)} MB")
        count += 1
        if count >= max_results:
            break
    return "\n".join(lines)


def kill_process_by_name(name: str) -> str:
    """Force-closes ALL processes matching `name` (destructive - routed
    through the confirmation flow, same as delete_path/shutdown)."""
    name = (name or "").strip()
    if not name:
        return "Kis process ko band karna hai, sir? Naam batayein."

    try:
        import psutil
    except ImportError:
        return "'pip install psutil' zaroori hai."

    killed = []
    for p in psutil.process_iter(["name"]):
        try:
            pname = (p.info.get("name") or "")
            if name.lower() in pname.lower():
                p.terminate()
                killed.append(pname)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    if not killed:
        return f"'{name}' naam ka koi running process nahi mila, sir."
    return f"Band kar diya: {', '.join(sorted(set(killed)))}"


def list_installed_apps(max_results: int = 40) -> str:
    """Best-effort list of installed applications. Windows: reads the
    registry's uninstall keys (names only - no license keys/paths of
    personal files). Other OSes: reports a graceful fallback."""
    system = platform.system()
    if system != "Windows":
        return ("Maazrat sir, installed apps ki poori list filhaal sirf Windows "
                "par support hai. Aap 'open <app name>' bol kar koi bhi app khol sakte hain.")

    try:
        import winreg
    except ImportError:
        return "Windows registry access nahi mila."

    names = set()
    roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, path in roots:
        try:
            key = winreg.OpenKey(hive, path)
        except OSError:
            continue
        for i in range(winreg.QueryInfoKey(key)[0]):
            try:
                sub_name = winreg.EnumKey(key, i)
                sub_key = winreg.OpenKey(key, sub_name)
                display_name, _ = winreg.QueryValueEx(sub_key, "DisplayName")
                if display_name:
                    names.add(display_name.strip())
            except OSError:
                continue

    if not names:
        return "Installed apps ki list nahi mil saki, sir."

    sorted_names = sorted(names, key=str.lower)[:max_results]
    return f"Installed apps ({len(sorted_names)} dikha raha hoon):\n" + "\n".join(f"- {n}" for n in sorted_names)


def network_info() -> str:
    """Reports harmless network status: local IP, connected Wi-Fi
    network NAME (SSID) - never the Wi-Fi password/key."""
    import socket as _socket

    lines = []
    try:
        hostname = _socket.gethostname()
        local_ip = _socket.gethostbyname(hostname)
        lines.append(f"Hostname: {hostname}")
        lines.append(f"Local IP: {local_ip}")
    except Exception:
        lines.append("Local IP nahi mil saka.")

    if platform.system() == "Windows":
        try:
            result = subprocess.run(
                ["netsh", "wlan", "show", "interfaces"],
                capture_output=True, text=True, timeout=5, check=False,
            )
            ssid = None
            signal = None
            for line in result.stdout.splitlines():
                line = line.strip()
                if line.startswith("SSID") and "BSSID" not in line and ":" in line:
                    ssid = line.split(":", 1)[1].strip()
                elif line.startswith("Signal") and ":" in line:
                    signal = line.split(":", 1)[1].strip()
            if ssid:
                lines.append(f"Wi-Fi network: {ssid}" + (f" (signal {signal})" if signal else ""))
        except Exception:
            pass

    return "\n".join(lines) if lines else "Network info nahi mil saki, sir."


def open_camera() -> str:
    system = platform.system()
    if system == "Windows":
        try:
            _open_windows_shell("microsoft.windows.camera:")
            return "Camera khol raha hoon, sir."
        except Exception as e:
            return f"Camera nahi khul saka: {e}"
    return "Maazrat sir, camera app filhaal sirf Windows par is command se khulti hai."


def restart_explorer() -> str:
    """Restarts Windows Explorer (fixes a frozen taskbar/desktop)."""
    if platform.system() != "Windows":
        return "Yeh command sirf Windows ke liye hai, sir."
    try:
        subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], check=False, capture_output=True)
        subprocess.Popen("explorer.exe")
        return "File Explorer restart kar diya, sir."
    except Exception as e:
        return f"Explorer restart nahi ho saka: {e}"


def toggle_dark_mode(enable: bool) -> str:
    """Toggles Windows 10/11 system + apps dark mode via the registry."""
    if platform.system() != "Windows":
        return "Yeh command sirf Windows ke liye hai, sir."
    try:
        import winreg
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        value = 0 if enable else 1
        winreg.SetValueEx(key, "AppsUseLightTheme", 0, winreg.REG_DWORD, value)
        winreg.SetValueEx(key, "SystemUsesLightTheme", 0, winreg.REG_DWORD, value)
        winreg.CloseKey(key)
        return f"Dark mode {'on' if enable else 'off'} kar diya, sir. (Kuch apps restart ke baad update hongi.)"
    except Exception as e:
        return f"Dark mode toggle nahi ho saka: {e}"
