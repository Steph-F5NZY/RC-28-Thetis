; Copyright (C) 2026 Steph Collas (F5NZY) - SPDX-License-Identifier: GPL-3.0-only
Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!define NAME_FR "RC-28 pour Thetis"
!define NAME_EN "RC-28 for Thetis"
!define SETTINGS "F5NZY RC28"     ; clé des réglages, inchangée depuis le début
!include "FileFunc.nsh"
Var OldDir
!define VER "0.15"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\F5NZY_RC28"
Name "$(AppName) ${VER}"
OutFile "RC-28_Thetis_v0.15_Setup.exe"
RequestExecutionLevel user
SetCompressor /SOLID lzma
!define MUI_ICON "rc28.ico"
; fenêtre de choix de la langue, à chaque installation ; choix retenu pour la désinstallation
!define MUI_LANGDLL_ALWAYSSHOW
!define MUI_LANGDLL_REGISTRY_ROOT HKCU
!define MUI_LANGDLL_REGISTRY_KEY "${UNKEY}"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"
!define MUI_LANGDLL_WINDOWTITLE "RC-28 Thetis"
!define MUI_LANGDLL_INFO "Langue / Language"
!define MUI_UNICON "rc28.ico"
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "$(RunText)"
!define MUI_FINISHPAGE_RUN_FUNCTION Launch
!define MUI_FINISHPAGE_SHOWREADME
!define MUI_FINISHPAGE_SHOWREADME_FUNCTION ShowReadme
!define MUI_FINISHPAGE_SHOWREADME_TEXT "$(ReadText)"
!insertmacro MUI_PAGE_WELCOME
!define MUI_PAGE_CUSTOMFUNCTION_LEAVE CheckDir
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
; la liste de choix suit cet ordre : Français en tête
!insertmacro MUI_LANGUAGE "French"
!insertmacro MUI_LANGUAGE "English"
LangString AppName ${LANG_ENGLISH} "${NAME_EN}"
LangString AppName ${LANG_FRENCH} "${NAME_FR}"
LangString RunText ${LANG_ENGLISH} "Start ${NAME_EN}"
LangString RunText ${LANG_FRENCH} "Lancer ${NAME_FR}"
LangString ReadText ${LANG_ENGLISH} "Read the user guide"
LangString ReadText ${LANG_FRENCH} "Lire le mode d'emploi"
LangString CloseApp ${LANG_ENGLISH} "Close ${NAME_EN}, then click Retry."
LangString CloseApp ${LANG_FRENCH} "Fermez ${NAME_FR} puis cliquez sur Réessayer."
LangString Need64 ${LANG_ENGLISH} "${NAME_EN} needs 64-bit Windows."
LangString Need64 ${LANG_FRENCH} "${NAME_FR} demande un Windows 64 bits."
LangString NoWrite ${LANG_ENGLISH} "This folder cannot be written to. Please choose another one."
LangString NoWrite ${LANG_FRENCH} "Impossible d'écrire dans ce dossier. Choisissez-en un autre."

Function ShowReadme
  StrCmp $LANGUAGE ${LANG_FRENCH} 0 en
  ExecShell "open" "$INSTDIR\LISEZMOI.txt"
  Return
  en:
  ExecShell "open" "$INSTDIR\README-EN.txt"
FunctionEnd

; refuse de continuer tant que l'application tourne (fichier verrouillé)
!macro CheckClosed DIR TAG
  retry_${TAG}:
  IfFileExists "${DIR}\python\pythonw.exe" 0 done_${TAG}
  ClearErrors
  FileOpen $0 "${DIR}\python\pythonw.exe" a
  IfErrors 0 closed_${TAG}
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "$(CloseApp)" /SD IDCANCEL IDRETRY retry_${TAG}
  Abort
  closed_${TAG}:
  FileClose $0
  done_${TAG}:
!macroend

!macro RemoveShortcuts
  Delete "$DESKTOP\F5NZY RC28.lnk"
  Delete "$SMPROGRAMS\F5NZY RC28.lnk"
  Delete "$DESKTOP\F5NZY RC-28.lnk"
  Delete "$SMPROGRAMS\F5NZY RC-28.lnk"
  Delete "$DESKTOP\${NAME_FR}.lnk"
  Delete "$SMPROGRAMS\${NAME_FR}.lnk"
  Delete "$DESKTOP\${NAME_EN}.lnk"
  Delete "$SMPROGRAMS\${NAME_EN}.lnk"
!macroend

!macro RemoveFiles DIR
  RMDir /r "${DIR}\python"
  RMDir /r "${DIR}\f5nzyrc28"
  Delete "${DIR}\f5nzyrc28.pyw"
  Delete "${DIR}\F5NZY_RC28.exe"
  Delete "${DIR}\F5NZY_RC-28.exe"
  Delete "${DIR}\RC-28_Thetis.exe"
  Delete "${DIR}\rc28.ico"
  Delete "${DIR}\LISEZMOI.txt"
  Delete "${DIR}\README-EN.txt"
  Delete "${DIR}\LICENSE.txt"
  Delete "${DIR}\LGPL-3.0.txt"
  Delete "${DIR}\NOTICE.txt"
  Delete "${DIR}\source\source.zip"
  RMDir "${DIR}\source"
  Delete "${DIR}\Desinstaller.exe"
  RMDir "${DIR}"
!macroend

Function .onInit
  ; Windows ni français ni anglais : anglais présélectionné
  StrCmp $LANGUAGE ${LANG_FRENCH} +2
  StrCpy $LANGUAGE ${LANG_ENGLISH}
  !insertmacro MUI_LANGDLL_DISPLAY
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "$(Need64)" /SD IDOK
    Abort
  ${EndIf}
  ; version déjà installée, sous l'un des noms : on retient son dossier et on garde l'emplacement
  StrCpy $OldDir ""
  StrCpy $INSTDIR "$LOCALAPPDATA\Programs\$(AppName)"
  ReadRegStr $0 HKCU "${UNKEY}" "InstallLocation"
  StrCmp $0 "" init_done
  StrCpy $OldDir $0
  ${GetParent} $0 $1
  StrCpy $INSTDIR "$1\$(AppName)"
  init_done:
FunctionEnd

; toujours dans un sous-dossier au nom de l'application, et seulement si l'on peut y écrire
Function CheckDir
  StrCpy $0 $INSTDIR 1 -1
  StrCmp $0 "\" 0 +2
  StrCpy $INSTDIR $INSTDIR -1
  ${GetFileName} $INSTDIR $0
  StrCmp $0 "$(AppName)" +2
  StrCpy $INSTDIR "$INSTDIR\$(AppName)"
  ClearErrors
  CreateDirectory "$INSTDIR"
  FileOpen $1 "$INSTDIR\essai.tmp" w
  IfErrors 0 writable
  MessageBox MB_ICONEXCLAMATION "$(NoWrite)" /SD IDOK
  Abort
  writable:
  FileClose $1
  Delete "$INSTDIR\essai.tmp"
FunctionEnd

Function Launch
  SetOutPath "$INSTDIR"
  Exec '"$INSTDIR\RC-28_Thetis.exe"'
FunctionEnd

Section
  !insertmacro CheckClosed "$INSTDIR" new
  StrCmp $OldDir "" no_old_running
  !insertmacro CheckClosed "$OldDir" old
  no_old_running:
  SetOutPath "$INSTDIR"
  ; une version précédente a pu laisser le code source : on le retire
  Delete "$INSTDIR\f5nzyrc28\control.py"
  Delete "$INSTDIR\f5nzyrc28\hidwin.py"
  Delete "$INSTDIR\f5nzyrc28\ui.py"
  Delete "$INSTDIR\f5nzyrc28\i18n.py"
  RMDir /r "$INSTDIR\f5nzyrc28\__pycache__"
  File /r "${APP}/*.*"
  File "rc28.ico"
  ; seul le mode d'emploi de la langue choisie, et l'application dans cette langue
  Delete "$INSTDIR\LISEZMOI.txt"
  Delete "$INSTDIR\README-EN.txt"
  StrCmp $LANGUAGE ${LANG_FRENCH} 0 english
  File "LISEZMOI.txt"
  WriteRegStr HKCU "Software\F5NZY\${SETTINGS}" "lang" "fr"
  Goto language_done
  english:
  File "README-EN.txt"
  WriteRegStr HKCU "Software\F5NZY\${SETTINGS}" "lang" "en"
  language_done:
  File "LICENSE.txt"
  File "LGPL-3.0.txt"
  File "NOTICE.txt"
  SetOutPath "$INSTDIR\source"
  File "source.zip"
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\Desinstaller.exe"
  ; retrait des raccourcis et du dossier d'une version précédente (les réglages restent)
  !insertmacro RemoveShortcuts
  StrCmp $OldDir "" no_old
  StrCmp $OldDir $INSTDIR no_old
  !insertmacro RemoveFiles "$OldDir"
  no_old:
  CreateShortCut "$DESKTOP\$(AppName).lnk" "$INSTDIR\RC-28_Thetis.exe" "" "$INSTDIR\rc28.ico"
  CreateShortCut "$SMPROGRAMS\$(AppName).lnk" "$INSTDIR\RC-28_Thetis.exe" "" "$INSTDIR\rc28.ico"
  ; même identité que la fenêtre, pour l'épinglage à la barre des tâches
  ExecWait '"$INSTDIR\python\pythonw.exe" -E -s "$INSTDIR\f5nzyrc28.pyw" --raccourcis "$DESKTOP\$(AppName).lnk" "$SMPROGRAMS\$(AppName).lnk"'
  ; une ancienne version dans le même dossier laisse son lanceur
  Delete "$INSTDIR\F5NZY_RC28.exe"
  Delete "$INSTDIR\F5NZY_RC-28.exe"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "$(AppName)"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VER}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "F5NZY"
  WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\rc28.ico"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Desinstaller.exe"'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
SectionEnd

Function un.onInit
  !insertmacro MUI_UNGETLANGUAGE
FunctionEnd

Section "Uninstall"
  !insertmacro CheckClosed "$INSTDIR" un
  !insertmacro RemoveShortcuts
  !insertmacro RemoveFiles "$INSTDIR"
  DeleteRegKey HKCU "${UNKEY}"
  DeleteRegKey HKCU "Software\F5NZY\${SETTINGS}"
SectionEnd
