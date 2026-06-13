/**
 * Path converter — Windows ↔ WSL2 path conversion.
 *
 * Critical: The VS Code extension runs on Windows, but the backend
 * runs inside Docker/WSL2. All workspace paths must be converted
 * to WSL2 format before sending to the backend.
 *
 * D:\MyWork\project → /mnt/d/MyWork/project
 */

/**
 * Check if a path is a Windows-style path.
 */
export function isWindowsPath(p: string): boolean {
    return /^[A-Za-z]:\\/.test(p) || /^[A-Za-z]:\//.test(p);
}

/**
 * Convert a Windows path to a WSL2-compatible path.
 *
 * @example
 * toWSL2Path('D:\\MyWork\\project')      → '/mnt/d/MyWork/project'
 * toWSL2Path('C:/Users/dev/code')        → '/mnt/c/Users/dev/code'
 * toWSL2Path('/mnt/d/already/wsl')       → '/mnt/d/already/wsl'   (unchanged)
 * toWSL2Path('/home/user/project')       → '/home/user/project'   (unchanged)
 */
export function toWSL2Path(windowsPath: string): string {
    // Already a Unix/WSL2 path — return as-is
    if (!isWindowsPath(windowsPath)) {
        return windowsPath;
    }

    // Extract drive letter and convert to lowercase
    const driveLetter = windowsPath[0].toLowerCase();

    // Remove the drive letter prefix (D:\ or D:/)
    const rest = windowsPath.substring(3);

    // Replace backslashes with forward slashes
    const unixRest = rest.replace(/\\/g, '/');

    return `/mnt/${driveLetter}/${unixRest}`;
}

/**
 * Convert a WSL2 path back to a Windows path.
 *
 * @example
 * toWindowsPath('/mnt/d/MyWork/project') → 'D:\\MyWork\\project'
 */
export function toWindowsPath(wsl2Path: string): string {
    const match = wsl2Path.match(/^\/mnt\/([a-z])\/(.*)/);
    if (!match) {
        return wsl2Path; // Not a WSL2 mount path
    }

    const driveLetter = match[1].toUpperCase();
    const rest = match[2].replace(/\//g, '\\');
    return `${driveLetter}:\\${rest}`;
}
