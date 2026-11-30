-- Thin wrapper so macOS treats each shortcut as an app (which can be granted
-- access to the Documents folder). The real work is in Resources/run.sh;
-- anything it prints is shown briefly as a message.
set scriptPath to POSIX path of (path to me) & "Contents/Resources/run.sh"
try
	set msg to do shell script quoted form of scriptPath
	if msg is not "" then display dialog msg buttons {"OK"} default button 1 with title "Workout Tracker" giving up after 3
on error errMsg
	display alert "Workout Tracker" message errMsg as critical
end try
