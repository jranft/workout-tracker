-- Thin wrapper so macOS treats the launcher as an app that can be granted
-- access to the Documents folder; the real work is in Resources/launch.sh.
set scriptPath to POSIX path of (path to me) & "Contents/Resources/launch.sh"
try
	do shell script quoted form of scriptPath
on error errMsg
	display alert "Workout Tracker" message errMsg as critical
end try
