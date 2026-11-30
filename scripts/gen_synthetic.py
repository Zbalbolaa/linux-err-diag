#!/usr/bin/env python3
"""Synthetic Linux error generator (no LLM): realistic templates x random slots.

    python scripts/gen_synthetic.py                       # -> data/synthetic.jsonl
    python scripts/gen_synthetic.py --train-per 12 --test-per 6 --seed 0

Each record: id, error, category, ref_page, ref_fix, template, split, source="synthetic".
Split is done BY TEMPLATE: every error format used in `test` is never seen in `train`,
so the test measures generalisation to new wordings, not memorisation of a template.
The out-of-scope tools of the real test set (kubectl, git, terraform) are never used here.
Authors: Yasser BENDI · Yassir ALAKHOUCH — UIR
"""
import argparse, json, pathlib, random, string

# ----------------------------------------------------------------------------- slot values
PKG = ["firefox", "vlc", "python-numpy", "linux-lts", "nodejs", "docker", "gimp", "neovim", "steam",
       "libreoffice-fresh", "qt6-base", "gcc", "openssl", "mesa", "pipewire", "cups", "kitty", "ffmpeg"]
AUR = ["yay", "paru", "visual-studio-code-bin", "google-chrome", "spotify", "zoom", "slack-desktop",
       "brave-bin", "discord_arch_electron", "timeshift", "pamac-aur", "octopi"]
SVC = ["nginx", "httpd", "sshd", "postgresql", "mariadb", "docker", "bluetooth", "cups", "NetworkManager",
       "systemd-resolved", "php-fpm", "redis", "cronie", "smb", "avahi-daemon"]
USR = ["yassir", "yasser", "alice", "bob", "student", "admin", "dev"]
HOST = ["archlinux.org", "github.com", "mirror.rackspace.com", "geo.mirror.pkgbuild.com", "google.com",
        "pypi.org", "aur.archlinux.org", "uir.ac.ma"]
IP = ["192.168.1.10", "192.168.56.10", "10.0.0.5", "172.16.0.20", "10.10.1.2"]
IFACE = ["wlan0", "wlp2s0", "enp0s3", "eth0", "enp3s0", "wlp0s20f3"]
SSID = ["UIR-Campus", "HomeWifi", "Livebox-3F2A", "eduroam", "iPhone de Yassir"]
DEV = ["/dev/sda1", "/dev/sdb1", "/dev/nvme0n1p2", "/dev/sdc1", "/dev/vda2", "/dev/nvme1n1p1"]
DISK = ["/dev/sda", "/dev/sdb", "/dev/nvme0n1", "/dev/vdb"]
MNT = ["/mnt", "/mnt/data", "/media/usb", "/home", "/mnt/backup"]
FS = ["ntfs", "exfat", "btrfs", "xfs", "vfat", "ext4"]
DIR = ["/srv/http", "/var/www/html", "/opt/app", "/home/yassir/project", "/data/shared"]
SCRIPT = ["deploy.sh", "backup.sh", "install.sh", "run.sh", "build.sh", "start.sh"]
KEY = ["id_ed25519", "id_rsa", "id_ecdsa"]
GPU = ["nvidia", "nouveau", "amdgpu", "i915", "radeon"]
DM = ["lightdm", "sddm", "gdm"]
MON = ["HDMI-1", "DP-1", "eDP-1", "HDMI-A-1", "DP-2"]
RES = ["1920x1080", "2560x1440", "3840x2160", "1366x768"]
KVER = ["6.11.9-arch1-1", "6.12.1-arch1-1", "6.6.63-1-lts", "6.10.14-arch1-1"]

def uuid(r): return "-".join("".join(r.choice("0123456789abcdef") for _ in range(n)) for n in (8, 4, 4, 4, 12))
def hexs(r, n=8): return "".join(r.choice("0123456789ABCDEF") for _ in range(n))
def num(r, a=1, b=9999): return str(r.randint(a, b))
def port(r): return r.choice(["22", "80", "443", "8080", "5432", "3306", "2222"])
def ver(r): return f"{r.randint(1, 9)}.{r.randint(0, 20)}.{r.randint(0, 9)}-{r.randint(1, 3)}"

SLOTS = {
    "pkg": lambda r: r.choice(PKG), "aur": lambda r: r.choice(AUR), "svc": lambda r: r.choice(SVC),
    "user": lambda r: r.choice(USR), "host": lambda r: r.choice(HOST), "ip": lambda r: r.choice(IP),
    "iface": lambda r: r.choice(IFACE), "ssid": lambda r: r.choice(SSID), "dev": lambda r: r.choice(DEV),
    "disk": lambda r: r.choice(DISK), "mnt": lambda r: r.choice(MNT), "fs": lambda r: r.choice(FS),
    "dir": lambda r: r.choice(DIR), "script": lambda r: r.choice(SCRIPT), "key": lambda r: r.choice(KEY),
    "gpu": lambda r: r.choice(GPU), "dm": lambda r: r.choice(DM), "mon": lambda r: r.choice(MON),
    "res": lambda r: r.choice(RES), "kver": lambda r: r.choice(KVER), "uuid": uuid, "hex": hexs,
    "n": num, "port": port, "ver": ver, "pid": lambda r: num(r, 300, 65000),
    "repo": lambda r: r.choice(["core", "extra", "multilib"]),
    "hh": lambda r: f"{r.randint(0, 23):02d}", "mm": lambda r: f"{r.randint(0, 59):02d}",
    "ss": lambda r: f"{r.randint(0, 59):02d}",
}

# ----------------------------------------------------------------------------- templates
# (id, category, ref_page, ref_fix, text)
T = [
 # ---------------- pacman
 ("pac01", "pacman", "Pacman/Package signing", "pacman -Sy archlinux-keyring && pacman -Su",
  "error: {pkg}: signature from \"Arch Linux Developer <dev@archlinux.org>\" is unknown trust\n:: File /var/cache/pacman/pkg/{pkg}-{ver}-x86_64.pkg.tar.zst is corrupted (invalid or corrupted package (PGP signature))."),
 ("pac02", "pacman", "Pacman/Package signing", "pacman -Sy archlinux-keyring && pacman -Su",
  "error: key \"{hex}{hex}\" could not be looked up remotely\nerror: required key missing from keyring\nerror: failed to commit transaction (unexpected error)"),
 ("pac03", "pacman", "Pacman", "remove the stale lock if no pacman is running: rm /var/lib/pacman/db.lck",
  "error: failed to init transaction (unable to lock database)\nerror: could not lock database: File exists\n  if you're sure a package manager is not already running, you can remove /var/lib/pacman/db.lck"),
 ("pac04", "pacman", "Pacman", "check which package owns the file (pacman -Qo); remove the stray file or use --overwrite for that path only",
  "error: failed to commit transaction (conflicting files)\n{pkg}: /usr/lib/python3.12/site-packages/{pkg}/__init__.py exists in filesystem\nErrors occurred, no packages were upgraded."),
 ("pac05", "pacman", "Arch User Repository", "the package is in the AUR: build it with makepkg -si (or an AUR helper)",
  "error: target not found: {aur}"),
 ("pac06", "pacman", "Mirrors", "refresh the mirrorlist (reflector) then pacman -Syyu",
  "error: failed retrieving file '{repo}.db' from {host} : The requested URL returned error: 404\nerror: failed to synchronize all databases (failed to retrieve some files)"),
 ("pac07", "pacman", "Mirrors", "refresh the mirrorlist (reflector) then pacman -Syyu",
  "error: failed retrieving file '{pkg}-{ver}-x86_64.pkg.tar.zst' from {host} : Operation too slow. Less than 1 bytes/sec transferred the last 10 seconds"),
 ("pac08", "pacman", "Makepkg", "install the missing build dependencies (base-devel) and rerun makepkg -s",
  "==> ERROR: Cannot find the fakeroot binary.\n==> ERROR: An unknown error has occurred. Exiting...\n(while building {aur} with makepkg)"),
 ("pac09", "pacman", "Makepkg", "import the PGP key listed in validpgpkeys (gpg --recv-keys) then rerun makepkg",
  "==> Verifying source file signatures with gpg...\n    {aur}-{ver}.tar.gz ... FAILED (unknown public key {hex}{hex})\n==> ERROR: One or more PGP signatures could not be verified!"),
 ("pac10", "pacman", "Pacman/Restore local database", "restore the local database from backup or rebuild it from the package cache",
  "error: could not open file /var/lib/pacman/local/{pkg}-{ver}/desc: No such file or directory\nerror: database 'local' is not valid (invalid or corrupted database)"),
 ("pac11", "pacman", "Pacman/Pacnew and Pacsave", "merge the .pacnew file with the current config (pacdiff), then remove it",
  "warning: /etc/pacman.conf installed as /etc/pacman.conf.pacnew\nwarning: /etc/{pkg}.conf installed as /etc/{pkg}.conf.pacnew"),
 ("pac12", "pacman", "Downgrading packages", "downgrade from the package cache: pacman -U /var/cache/pacman/pkg/<old version>",
  "warning: {pkg}: downgrading from version {ver} to version {ver}\n:: {pkg} needs the previous version, the current one crashes after upgrade"),
 ("pac13", "pacman", "System maintenance", "do a full upgrade: pacman -Syu (partial upgrades are unsupported)",
  "{pkg}: symbol lookup error: /usr/lib/lib{pkg}.so.{n}: undefined symbol: g_{pkg}_init\n(after installing a single package with pacman -Sy {pkg})"),
 ("pac14", "pacman", "Pacman", "free space in the cache (paccache -r) or on the root partition, then retry",
  "error: Partition / too full: {n} blocks needed, {n} blocks free\nerror: not enough free disk space\nerror: failed to commit transaction (not enough free disk space)"),
 ("pac15", "pacman", "Pkgfile", "find the package that provides the command with pkgfile, then install it",
  "bash: {pkg}-cli: command not found\n(pkgfile hint: the command is provided by a package that is not installed)"),
 ("pac16", "pacman", "Pacman", "resolve the dependency (install the provider or remove the conflicting package)",
  "error: failed to prepare transaction (could not satisfy dependencies)\n:: installing {pkg} ({ver}) breaks dependency '{pkg}={ver}' required by {aur}"),
 # ---------------- boot_systemd
 ("boo01", "boot_systemd", "Systemd", "read journalctl -xeu <unit>, fix the config, systemctl restart <unit>",
  "Job for {svc}.service failed because the control process exited with error code.\nSee \"systemctl status {svc}.service\" and \"journalctl -xeu {svc}.service\" for details."),
 ("boo02", "boot_systemd", "Systemd", "check the unit name / install the package, then systemctl daemon-reload",
  "Failed to start {svc}.service: Unit {svc}.service not found."),
 ("boo03", "boot_systemd", "Systemd", "the unit restarts too fast: read the journal, fix the cause, then systemctl reset-failed",
  "{svc}.service: Start request repeated too quickly.\n{svc}.service: Failed with result 'exit-code'.\nFailed to start {svc}.service."),
 ("boo04", "boot_systemd", "GRUB", "from a live ISO: mount, arch-chroot, reinstall linux, grub-mkconfig -o /boot/grub/grub.cfg",
  "error: file '/boot/vmlinuz-linux' not found.\nerror: you need to load the kernel first.\nPress any key to continue..."),
 ("boo05", "boot_systemd", "GRUB", "reinstall GRUB from a chroot (grub-install) and regenerate grub.cfg",
  "error: unknown filesystem.\nEntering rescue mode...\ngrub rescue>"),
 ("boo06", "boot_systemd", "Persistent block device naming", "check real UUIDs with blkid, fix the kernel cmdline / fstab, mkinitcpio -P",
  "ERROR: device 'UUID={uuid}' not found. Skipping fsck.\nmount: /new_root: can't find UUID={uuid}.\nYou are now being dropped into an emergency shell."),
 ("boo07", "boot_systemd", "Fstab", "fix the wrong line in /etc/fstab (blkid for UUIDs), then systemctl daemon-reload",
  "[FAILED] Failed to mount {mnt}.\n[DEPEND] Dependency failed for Local File Systems.\nYou are in emergency mode. After logging in, type \"journalctl -xb\" to view system logs"),
 ("boo08", "boot_systemd", "Mkinitcpio", "regenerate the initramfs: mkinitcpio -P (check HOOKS and MODULES)",
  "==> ERROR: module not found: '{gpu}'\n==> WARNING: errors were encountered during the build. The image may not be complete."),
 ("boo09", "boot_systemd", "Kernel module", "the module does not match the running kernel: reboot into the updated kernel or reinstall it",
  "modprobe: FATAL: Module {gpu} not found in directory /lib/modules/{kver}"),
 ("boo10", "boot_systemd", "Microcode", "install intel-ucode or amd-ucode and regenerate the boot loader config",
  "microcode: CPU{n}: patch_level=0x{hex}\nx86/cpu: SGX disabled by BIOS. microcode updated early is missing, firmware bug workaround active"),
 ("boo11", "boot_systemd", "Systemd/Journal", "vacuum the journal: journalctl --vacuum-size=200M, set SystemMaxUse",
  "systemd-journald[{pid}]: Under memory pressure, flushing caches.\nsystemd-journald[{pid}]: /var/log/journal/{hex}{hex}/system.journal: Journal file corrupted, rotating."),
 ("boo12", "boot_systemd", "Systemd-boot", "reinstall systemd-boot with bootctl install and check the loader entries",
  "bootctl: Failed to install EFI boot loader: No such file or directory\nCouldn't find EFI system partition. It is recommended to mount it to /boot or /efi."),
 ("boo13", "boot_systemd", "Kernel parameters", "fix the root= parameter in the boot loader entry",
  "Kernel panic - not syncing: VFS: Unable to mount root fs on unknown-block(0,0)\nCPU: {n} PID: 1 Comm: swapper/0 Not tainted {kver}"),
 ("boo14", "boot_systemd", "Systemd/Timers", "fix OnCalendar syntax, systemctl daemon-reload, enable the .timer",
  "{svc}-backup.timer: Timer unit lacks value setting. Refusing.\nFailed to start {svc}-backup.timer: Unit {svc}-backup.timer has a bad unit file setting."),
 ("boo15", "boot_systemd", "Unified Extensible Firmware Interface/Secure Boot", "sign the boot loader and kernel (sbctl) or disable Secure Boot",
  "Verification failed: (0x1A) Security Violation\nFailed to load image \\EFI\\Linux\\arch-linux.efi: Access Denied"),
 ("boo16", "boot_systemd", "General troubleshooting", "boot with systemd.unit=rescue.target and read journalctl -b -1",
  "A start job is running for /dev/disk/by-uuid/{uuid} (1min 30s / no limit)\nTimed out waiting for device /dev/disk/by-uuid/{uuid}."),
 # ---------------- network
 ("net01", "network", "Domain name resolution", "check /etc/resolv.conf / resolvectl status, set a DNS server or enable systemd-resolved",
  "ping: {host}: Temporary failure in name resolution"),
 ("net02", "network", "Domain name resolution", "check /etc/resolv.conf / resolvectl status, set a DNS server or enable systemd-resolved",
  "curl: (6) Could not resolve host: {host}"),
 ("net03", "network", "OpenSSH", "on the server: systemctl enable --now sshd; check Port and the firewall",
  "ssh: connect to host {ip} port {port}: Connection refused"),
 ("net04", "network", "OpenSSH", "the host key changed: verify it, then ssh-keygen -R <host>",
  "@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n@    WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED!     @\nOffending ECDSA key in /home/{user}/.ssh/known_hosts:{n}\nHost key verification failed."),
 ("net05", "network", "NetworkManager", "provide the Wi-Fi secret: nmcli device wifi connect <SSID> --ask",
  "Error: Connection activation failed: Secrets were required, but not provided.\n(connecting to '{ssid}')"),
 ("net06", "network", "NetworkManager", "start NetworkManager: systemctl enable --now NetworkManager",
  "Error: NetworkManager is not running."),
 ("net07", "network", "Network configuration/Wireless", "unblock the radio: rfkill unblock wifi, then bring the interface up",
  "RTNETLINK answers: Operation not possible due to RF-kill\n(ip link set {iface} up)"),
 ("net08", "network", "Iwd", "check the passphrase / forget the network in iwctl, then reconnect",
  "[iwd]# station {iface} connect \"{ssid}\"\nOperation failed\niwd: {iface}: authentication timed out"),
 ("net09", "network", "Dhcpcd", "do not run dhcpcd and NetworkManager together; restart the one in use",
  "dhcpcd[{pid}]: {iface}: no IPv6 Routers available\ndhcpcd[{pid}]: {iface}: DHCP lease expired\ndhcpcd[{pid}]: timed out"),
 ("net10", "network", "Network configuration", "check the default route and gateway: ip route; add it or restart the network manager",
  "connect: Network is unreachable\n(ping -c 3 {ip})"),
 ("net11", "network", "Network configuration", "the interface name is wrong or down: ip link, then ip link set <iface> up",
  "Cannot find device \"{iface}\"\nDevice \"{iface}\" does not exist."),
 ("net12", "network", "Nftables", "fix the syntax in /etc/nftables.conf, then nft -c -f to check",
  "/etc/nftables.conf:{n}:{n}-{n}: Error: syntax error, unexpected newline, expecting string\nnft: Failed to load ruleset"),
 ("net13", "network", "Iptables", "a rule drops the traffic: iptables -L -n -v, fix or remove the DROP rule",
  "curl: (28) Failed to connect to {ip} port {port} after 130001 ms: Couldn't connect to server\n(iptables -L shows policy DROP on INPUT)"),
 ("net14", "network", "Systemd-resolved", "fix the stub resolver: ln -sf /run/systemd/resolve/stub-resolv.conf /etc/resolv.conf",
  "resolvectl: Failed to get global data: Unit dbus-org.freedesktop.resolve1.service not found.\nsystemd-resolved is not running"),
 ("net15", "network", "Proxy server", "set or unset http_proxy/https_proxy consistently, check the proxy address",
  "curl: (7) Failed to connect to proxy.{host} port 3128 after {n} ms: Connection refused\n(HTTPS_PROXY is set in the environment)"),
 ("net16", "network", "OpenSSH", "the server rejected the key: check authorized_keys and its permissions (600) on the server",
  "{user}@{ip}: Permission denied (publickey).\nssh: connect to host {ip}: Permission denied (publickey,password)."),
 # ---------------- permissions
 ("per01", "permissions", "File permissions and attributes", "make the script executable: chmod u+x <script>",
  "bash: ./{script}: Permission denied"),
 ("per02", "permissions", "Sudo", "as root: usermod -aG wheel <user>, then visudo and uncomment %wheel",
  "{user} is not in the sudoers file.  This incident will be reported."),
 ("per03", "permissions", "SSH keys", "restrict the key: chmod 600 ~/.ssh/<key> (and 700 on ~/.ssh)",
  "@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n@         WARNING: UNPROTECTED PRIVATE KEY FILE!          @\nPermissions 0644 for '/home/{user}/.ssh/{key}' are too open."),
 ("per04", "permissions", "File permissions and attributes", "give execute (search) permission on each parent directory: chmod o+x",
  "[core:error] [pid {pid}] (13)Permission denied: AH00035: access to /index.html denied because search permissions are missing on a component of the path {dir}"),
 ("per05", "permissions", "File permissions and attributes", "the file is immutable: lsattr, then chattr -i <file>",
  "rm: cannot remove '{dir}/config.lock': Operation not permitted\n(lsattr shows ----i---------e------- {dir}/config.lock)"),
 ("per06", "permissions", "Users and groups", "add the user to the right group (usermod -aG <group>), log out and back in",
  "Got permission denied while trying to connect to the socket at /run/{svc}.sock: connect: permission denied\n(user {user} is not in group {svc})"),
 ("per07", "permissions", "Users and groups", "fix the ownership: chown -R <user>: <dir>",
  "cp: cannot create regular file '{dir}/{script}': Permission denied\n(owner of {dir} is root, current user is {user})"),
 ("per08", "permissions", "Su", "use the correct root password, or sudo -i if root has no password",
  "su: Authentication failure"),
 ("per09", "permissions", "Polkit", "authorise the action with a polkit rule or run it as an admin user",
  "Error creating textual authentication agent: Error opening current controlling terminal for the process (`/dev/tty'): No such device or address\n==== AUTHENTICATION FAILED ====\nFailed to start {svc}.service: Access denied"),
 ("per10", "permissions", "Access Control Lists", "grant access with setfacl -m u:<user>:rx <dir> and check getfacl",
  "ls: cannot open directory '{dir}': Permission denied\n(getfacl shows user::rwx group::--- other::--- mask::---)"),
 ("per11", "permissions", "Umask", "set a sane umask (022) in the shell profile or the service unit",
  "{svc}: created files are not readable by the group: -rw------- {dir}/upload.log\n(umask is 0077 for user {user})"),
 ("per12", "permissions", "AppArmor", "adjust the AppArmor profile (aa-complain to test) instead of disabling AppArmor",
  "audit: type=1400 apparmor=\"DENIED\" operation=\"open\" profile=\"/usr/bin/{svc}\" name=\"{dir}/data.db\" pid={pid} comm=\"{svc}\" requested_mask=\"r\" denied_mask=\"r\""),
 ("per13", "permissions", "Reset lost root password", "boot with init=/bin/bash, remount rw, passwd root",
  "Login incorrect\narchlinux login: root\nPassword:\nLogin incorrect (root password lost)"),
 ("per14", "permissions", "Capabilities", "grant the capability instead of running as root: setcap cap_net_bind_service=+ep <binary>",
  "Error: listen tcp :{port}: bind: permission denied\n({svc} started as user {user} on a privileged port)"),
 ("per15", "permissions", "Doas", "create /etc/doas.conf with 'permit <user> as root' and chmod 0400",
  "doas: Operation not permitted\ndoas: /etc/doas.conf: No such file or directory"),
 ("per16", "permissions", "PAM", "the account is locked by faillock: faillock --user <user> --reset",
  "pam_faillock(sudo:auth): Consecutive login failures for user {user} account temporarily locked\nsudo: 3 incorrect password attempts"),
 # ---------------- disks
 ("dsk01", "disks", "File systems", "identify the filesystem (lsblk -f), install its tools (ntfs-3g, exfatprogs), mount -t <type>",
  "mount: {mnt}: wrong fs type, bad option, bad superblock on {dev}, missing codepage or helper program, or other error."),
 ("dsk02", "disks", "Fsck", "target the partition, not the disk; try a backup superblock: e2fsck -b 32768 <partition>",
  "e2fsck: Bad magic number in super-block while trying to open {disk}\nThe superblock could not be read or does not describe a valid ext2/ext3/ext4 filesystem."),
 ("dsk03", "disks", "Fsck", "unmount the filesystem first, then run fsck",
  "e2fsck {ver}\n{dev} is mounted.\ne2fsck: Cannot continue, aborting."),
 ("dsk04", "disks", "Swap", "recreate the swap file without holes (btrfs filesystem mkswapfile on Btrfs), chmod 600, mkswap, swapon",
  "swapon: /swapfile: swapon failed: Invalid argument\nswapon: /swapfile: skipping - it appears to have holes."),
 ("dsk05", "disks", "Swap", "fix permissions: chmod 600 /swapfile",
  "swapon: /swapfile: insecure permissions 0644, fix with: chmod 0600 /swapfile"),
 ("dsk06", "disks", "Fdisk", "re-read the partition table (partprobe) or reboot after repartitioning",
  "Re-reading the partition table failed.: Device or resource busy\nThe kernel still uses the old table. The new table will be used at the next reboot."),
 ("dsk07", "disks", "GPT fdisk", "repair or convert the partition table with gdisk",
  "Warning! Main partition table CRC mismatch! Loaded backup partition table instead of main partition table!\nCaution: invalid main GPT header, but valid backup; regenerating main header from backup!\n(on {disk})"),
 ("dsk08", "disks", "Btrfs", "check space with btrfs filesystem usage; balance or delete snapshots",
  "BTRFS warning (device {dev}): no space left, need {n}, have 0\ncp: error writing '{mnt}/backup.tar': No space left on device"),
 ("dsk09", "disks", "Ext4", "check and repair the ext4 filesystem from a live system: e2fsck -f",
  "EXT4-fs error (device {dev}): ext4_lookup:{n}: inode #{n}: comm {svc}: deleted inode referenced: {n}\nEXT4-fs ({dev}): Remounting filesystem read-only"),
 ("dsk10", "disks", "Dm-crypt", "open the LUKS container with the right key: cryptsetup open; check the crypttab entry",
  "No key available with this passphrase.\nCannot open device {dev} (cryptsetup luksOpen)"),
 ("dsk11", "disks", "LVM", "activate the volume group: vgchange -ay, then mount the logical volume",
  "  Volume group \"vg{n}\" not found\n  Cannot process volume group vg{n}\nmount: {mnt}: special device /dev/vg{n}/data does not exist."),
 ("dsk12", "disks", "S.M.A.R.T.", "back up now and replace the drive; check smartctl -a",
  "smartd[{pid}]: Device: {disk} [SAT], {n} Currently unreadable (pending) sectors\nsmartd[{pid}]: Device: {disk} [SAT], FAILED SMART self-check. BACK UP DATA NOW!"),
 ("dsk13", "disks", "Udisks", "the device is busy: close files using it (lsof, fuser -m), then unmount",
  "umount: {mnt}: target is busy.\n        (In some cases useful info about processes that use the device is found by lsof(8) or fuser(1).)"),
 ("dsk14", "disks", "FAT", "repair the FAT filesystem with fsck.vfat -a",
  "FAT-fs ({dev}): Volume was not properly unmounted. Some data may be corrupt. Please run fsck.\nFAT-fs ({dev}): error, fat_get_cluster: invalid cluster chain (i_pos {n})"),
 ("dsk15", "disks", "Parted", "align the partition or fix the units in parted",
  "Warning: The resulting partition is not properly aligned for best performance: {n}s % 2048s != 0s\nError: Partition(s) {n} on {disk} have been written, but we have been unable to inform the kernel of the change"),
 ("dsk16", "disks", "File recovery", "stop writing to the disk; recover with testdisk/photorec from another system",
  "rm: removed '{dir}/thesis.pdf' by mistake on {dev}; extundelete: inode not found, file data may be overwritten"),
 # ---------------- display
 ("dis01", "display", "Xorg", "read /var/log/Xorg.0.log, install the right driver (mesa, xf86-video-*, nvidia), remove a stale xorg.conf",
  "(EE) no screens found(EE)\nFatal server error:\n(EE) Cannot run in framebuffer mode. Please specify busIDs for all framebuffer devices"),
 ("dis02", "display", "NVIDIA", "the kernel module is missing or mismatched: install nvidia (or nvidia-dkms) matching the kernel, reboot",
  "NVIDIA-SMI has failed because it couldn't communicate with the NVIDIA driver. Make sure that the latest NVIDIA driver is installed and running."),
 ("dis03", "display", "NVIDIA", "blacklist nouveau and rebuild the initramfs, or remove the conflicting driver",
  "NVRM: The NVIDIA probe routine was not called for 1 device(s).\nNVRM: This can occur when a driver such as: nouveau, rivafb, nvidiafb or rivatv was loaded and obtained ownership of the NVIDIA device(s)."),
 ("dis04", "display", "LightDM", "configure the greeter in /etc/lightdm/lightdm.conf and install it, then restart lightdm",
  "Failed to start Light Display Manager.\nlightdm.service: Main process exited, code=exited, status=1/FAILURE\nlightdm: Failed to find session configuration default"),
 ("dis05", "display", "Display manager", "enable exactly one display manager: systemctl enable <dm> (disable the others)",
  "Failed to enable unit: File /etc/systemd/system/display-manager.service already exists and is a symlink to /usr/lib/systemd/system/{dm}.service."),
 ("dis06", "display", "SDDM", "check the theme and the X/Wayland session files, then restart sddm",
  "sddm-greeter: Failed to find theme \"breeze-{n}\"\nsddm: Greeter session started, then crashed: Display server stopped"),
 ("dis07", "display", "GDM", "check journalctl -b -u gdm; disable Wayland in /etc/gdm/custom.conf if the driver lacks support",
  "gdm-x-session[{pid}]: (EE) Failed to load module \"{gpu}\" (module does not exist, 0)\ngdm: GdmDisplay: Session never registered, failing"),
 ("dis08", "display", "Xrandr", "add the mode with cvt + xrandr --newmode/--addmode, then xrandr --output",
  "xrandr: cannot find mode \"{res}\"\nwarning: output {mon} not found; ignoring"),
 ("dis09", "display", "Wayland", "the compositor needs DRM/KMS: enable kernel mode setting for the GPU driver",
  "Could not initialize EGL display: EGL_NOT_INITIALIZED\nwlroots: Failed to open any DRM device\n(sway exiting)"),
 ("dis10", "display", "Kernel mode setting", "enable early KMS: add the GPU module to MODULES in mkinitcpio.conf",
  "[drm:{gpu}_init [{gpu}]] *ERROR* Modeset required but not enabled\nfb0: switching to {gpu}drmfb from EFI VGA"),
 ("dis11", "display", "AMDGPU", "install vulkan-radeon/mesa and enable amdgpu for older cards (amdgpu.si_support=1)",
  "amdgpu {n}:00.0: amdgpu: Fatal error during GPU init\n[drm:amdgpu_init [amdgpu]] *ERROR* amdgpu requires firmware installed"),
 ("dis12", "display", "Hardware video acceleration", "install the VA-API driver (intel-media-driver / libva-mesa-driver) and set LIBVA_DRIVER_NAME",
  "libva error: vaGetDriverNameByIndex() failed with unknown libva error, driver_name = (null)\nvaInitialize failed with error code -1 (unknown libva error)"),
 ("dis13", "display", "Multihead", "configure the second output with xrandr or a monitor section in xorg.conf.d",
  "xrandr: Configure crtc {n} failed\n(only one monitor detected, {mon} stays black)"),
 ("dis14", "display", "Intel graphics", "use the modesetting driver (remove xf86-video-intel) or enable GuC/HuC",
  "i915 {n}:00.02.0: [drm] *ERROR* GPU HANG: ecode 12:1:85dffffb, in Xorg [{pid}]\ni915 {n}:00.02.0: Resetting rcs0 for hang on rcs0"),
 ("dis15", "display", "Nouveau", "use the proprietary NVIDIA driver or add nouveau.modeset=1",
  "nouveau {n}:01:00.0: fifo: SCHED_ERROR 20 []\nnouveau {n}:01:00.0: Xorg[{pid}]: channel {n} killed!"),
 ("dis16", "display", "Display Power Management Signaling", "disable DPMS/screen blanking with xset -dpms and xset s off",
  "screen goes black after {n} minutes and does not wake on {mon}\n(xset q shows DPMS is Enabled, Standby: 600)"),
 # ---------------- other (out of scope: tools outside the Arch system corpus)
 ("oth01", "other", "", "ESCALATE", "docker: Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"),
 ("oth02", "other", "", "ESCALATE", "npm ERR! code ERESOLVE\nnpm ERR! ERESOLVE unable to resolve dependency tree\nnpm ERR! Found: react@{ver}"),
 ("oth03", "other", "", "ESCALATE", "Traceback (most recent call last):\n  File \"/home/{user}/project/app.py\", line {n}, in <module>\n    import {pkg}\nModuleNotFoundError: No module named '{pkg}'"),
 ("oth04", "other", "", "ESCALATE", "Exception in thread \"main\" java.lang.NullPointerException\n\tat com.uir.app.Main.run(Main.java:{n})"),
 ("oth05", "other", "", "ESCALATE", "error[E0382]: borrow of moved value: `config`\n  --> src/main.rs:{n}:{n}"),
 ("oth06", "other", "", "ESCALATE", "ERROR 1045 (28000): Access denied for user '{user}'@'localhost' (using password: YES)"),
 ("oth07", "other", "", "ESCALATE", "psql: error: connection to server on socket \"/run/postgresql/.s.PGSQL.5432\" failed: FATAL:  role \"{user}\" does not exist"),
 ("oth08", "other", "", "ESCALATE", "An error occurred (AccessDenied) when calling the ListBuckets operation: Access Denied"),
 ("oth09", "other", "", "ESCALATE", "Error: listen EADDRINUSE: address already in use :::{port}\n    at Server.setupListenHandle [as _listen2] (node:net:{n}:{n})"),
 ("oth10", "other", "", "ESCALATE", "CMake Error at CMakeLists.txt:{n} (find_package):\n  Could not find a package configuration file provided by \"Qt6\""),
 ("oth11", "other", "", "ESCALATE", "src/main.c:{n}:{n}: error: implicit declaration of function '{pkg}_init' [-Wimplicit-function-declaration]"),
 ("oth12", "other", "", "ESCALATE", "PHP Fatal error:  Uncaught Error: Call to undefined function mysqli_connect() in {dir}/index.php:{n}"),
 ("oth13", "other", "", "ESCALATE", "fatal: [{ip}]: UNREACHABLE! => {{\"changed\": false, \"msg\": \"Failed to connect to the host via ssh\"}} (ansible)"),
 ("oth14", "other", "", "ESCALATE", "torch.cuda.OutOfMemoryError: CUDA out of memory. Tried to allocate {n}.00 MiB"),
 ("oth15", "other", "", "ESCALATE", "! LaTeX Error: File `{pkg}.sty' not found.\nType X to quit or <RETURN> to proceed"),
 ("oth16", "other", "", "ESCALATE", "Error: Could not find or load main class com.uir.{pkg}.App\nCaused by: java.lang.ClassNotFoundException"),
]

# ----------------------------------------------------------------------------- realism noise
PREFIX = ["", "", "", "", "Nov 25 {hh}:{mm}:{ss} archlinux "]   # sometimes copied from the journal

def fill(text, r):
    # one value per slot name inside an error, so the same package / UUID / user stays consistent
    out = text
    for name, fn in SLOTS.items():
        if "{" + name + "}" in out:
            out = out.replace("{" + name + "}", fn(r))
    return out.replace("{{", "{").replace("}}", "}")

def noisy(text, r):
    p = r.choice(PREFIX)
    if p: text = fill(p, r) + text
    if r.random() < .15: text = text.splitlines()[0]          # users often paste one line only
    return text

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(pathlib.Path(__file__).resolve().parent.parent / "data/synthetic.jsonl"))
    ap.add_argument("--train-per", type=int, default=12)
    ap.add_argument("--test-per", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    r = random.Random(a.seed)
    rows, seen = [], set()
    by_cat = {}
    for t in T: by_cat.setdefault(t[1], []).append(t)
    for cat, temps in by_cat.items():
        order = temps[:]; random.Random(f"{a.seed}-{cat}").shuffle(order)
        test_ids = {t[0] for t in order[: max(1, len(order) // 3)]}     # 1/3 of the templates -> test
        for tid, c, page, fix, text in temps:
            split = "test" if tid in test_ids else "train"
            k = a.test_per if split == "test" else a.train_per
            made, tries = 0, 0
            while made < k and tries < 50 * k:
                tries += 1
                e = noisy(fill(text, r), r)
                if e in seen: continue
                seen.add(e); made += 1
                rows.append(dict(id=f"S{len(rows) + 1:04d}", error=e, category=c, ref_page=page or None,
                                 ref_fix=fix, template=tid, split=split, source="synthetic"))
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for x in rows: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    tr = sum(x["split"] == "train" for x in rows)
    print(f"{len(rows)} synthetic errors -> {out}  ({tr} train / {len(rows) - tr} test, "
          f"{len(T)} templates, test templates never seen in train)")

if __name__ == "__main__":
    main()
