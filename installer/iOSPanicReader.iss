; Установщик iOS Panic Reader для Windows (Inno Setup 6).
; Сборка: ISCC /DAppVersion=0.4.2 installer\iOSPanicReader.iss  (exe должен лежать в dist\)
; Ставится для текущего пользователя без прав администратора — так автообновление
; может само заменять программу. Данные пользователя (Документы\iOSPanicReader) не трогаются.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6F0B5D3E-2A4C-4F8B-9C1D-7E3A5B2C9D41}
AppName=iOS Panic Reader
AppVersion={#AppVersion}
AppVerName=iOS Panic Reader {#AppVersion}
AppPublisher=mr1garik
AppPublisherURL=https://github.com/mr1garik/ios-panic-reader
AppSupportURL=https://github.com/mr1garik/ios-panic-reader/issues
AppUpdatesURL=https://github.com/mr1garik/ios-panic-reader/releases
DefaultDirName={localappdata}\Programs\iOS Panic Reader
DefaultGroupName=iOS Panic Reader
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=iOSPanicReader-Setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\iOSPanicReader.exe
UninstallDisplayName=iOS Panic Reader
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ChangesAssociations=yes
RestartApplications=no

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "uk"; MessagesFile: "compiler:Languages\Ukrainian.isl"

[CustomMessages]
en.AssocTask=Open iOS logs (.ips, .panic) in iOS Panic Reader
ru.AssocTask=Открывать логи iOS (.ips, .panic) в iOS Panic Reader
uk.AssocTask=Відкривати логи iOS (.ips, .panic) в iOS Panic Reader
en.OpenWith=Open in iOS Panic Reader
ru.OpenWith=Открыть в iOS Panic Reader
uk.OpenWith=Відкрити в iOS Panic Reader
en.LogType=iOS log
ru.LogType=Лог iOS
uk.LogType=Лог iOS

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "assoc"; Description: "{cm:AssocTask}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\iOSPanicReader.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\iOS Panic Reader"; Filename: "{app}\iOSPanicReader.exe"
Name: "{autodesktop}\iOS Panic Reader"; Filename: "{app}\iOSPanicReader.exe"; Tasks: desktopicon

[Registry]
; двойной клик по логу и «Открыть в iOS Panic Reader» в меню правой кнопки (для текущего пользователя)
Root: HKA; Subkey: "Software\Classes\iOSPanicReader.log"; ValueType: string; ValueName: ""; ValueData: "{cm:LogType}"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\iOSPanicReader.log\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\iOSPanicReader.exe,0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\iOSPanicReader.log\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\iOSPanicReader.exe"" ""%1"""; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\.ips"; ValueType: string; ValueName: ""; ValueData: "iOSPanicReader.log"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\.ips\OpenWithProgids"; ValueType: string; ValueName: "iOSPanicReader.log"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\.panic"; ValueType: string; ValueName: ""; ValueData: "iOSPanicReader.log"; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\.panic\OpenWithProgids"; ValueType: string; ValueName: "iOSPanicReader.log"; ValueData: ""; Flags: uninsdeletevalue; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader"; ValueType: string; ValueName: ""; ValueData: "{cm:OpenWith}"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\iOSPanicReader.exe,0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\SystemFileAssociations\.ips\shell\iOSPanicReader\command"; ValueType: string; ValueName: ""; ValueData: """{app}\iOSPanicReader.exe"" ""%1"""; Tasks: assoc
; папка с логами: правой кнопкой → «Открыть в iOS Panic Reader»
Root: HKA; Subkey: "Software\Classes\Directory\shell\iOSPanicReader"; ValueType: string; ValueName: ""; ValueData: "{cm:OpenWith}"; Flags: uninsdeletekey; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\Directory\shell\iOSPanicReader"; ValueType: string; ValueName: "Icon"; ValueData: "{app}\iOSPanicReader.exe,0"; Tasks: assoc
Root: HKA; Subkey: "Software\Classes\Directory\shell\iOSPanicReader\command"; ValueType: string; ValueName: ""; ValueData: """{app}\iOSPanicReader.exe"" ""%1"""; Tasks: assoc
; автозапуск включают в настройках программы; при удалении программы он убирается
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "iOSPanicReader"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\iOSPanicReader.exe"; Description: "{cm:LaunchProgram,iOS Panic Reader}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; только то, что лежит рядом с программой; данные в Документах остаются
Type: files; Name: "{app}\*.new.exe"
