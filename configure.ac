dnl -*- Autoconf -*-
dnl configure.ac for setgcl

AC_PREREQ([2.69])
AC_INIT([setgcl], [0.1.1], [katou.takeharu@aist.go.jp])

AC_CONFIG_SRCDIR([src/setgcl/__init__.py])
AC_CONFIG_AUX_DIR([build-aux])
AC_CONFIG_MACRO_DIR([m4])
AM_INIT_AUTOMAKE([foreign])
AC_PROG_CC
AM_PATH_PYTHON([3.9])

AM_GNU_GETTEXT([external])
AM_GNU_GETTEXT_VERSION([0.21])
AC_SUBST([GETTEXT_PACKAGE], [setgcl])

AC_ARG_WITH([bash-completion-dir],
  [AS_HELP_STRING([--with-bash-completion-dir=DIR],
                  [directory for bash completion scripts])],
  [bash_completion_dir="$withval"],
  [bash_completion_dir=""])
if test "x$bash_completion_dir" = "x"; then
  bash_completion_dir='${datarootdir}/bash-completion/completions'
fi
AC_SUBST([BASH_COMPLETION_DIR], [$bash_completion_dir])

AC_ARG_WITH([zsh-completion-dir],
  [AS_HELP_STRING([--with-zsh-completion-dir=DIR],
                  [directory for zsh completion scripts])],
  [zsh_completion_dir="$withval"],
  [zsh_completion_dir=""])
if test "x$zsh_completion_dir" = "x"; then
  zsh_completion_dir='${datarootdir}/zsh/site-functions'
fi
AC_SUBST([ZSH_COMPLETION_DIR], [$zsh_completion_dir])

AC_PATH_PROG([CLOC], [cloc], [:])

AC_ARG_WITH([ptp-wait-ready-unit],
  [AS_HELP_STRING([--with-ptp-wait-ready-unit=UNIT],
                  [ptp-wait-ready systemd unit required before setgcl])],
  [ptp_wait_ready_unit="$withval"],
  [ptp_wait_ready_unit="ptp-wait-ready.service"])
AS_IF([
  test -z "$ptp_wait_ready_unit" ||
  test "x$ptp_wait_ready_unit" = "xyes" ||
  test "x$ptp_wait_ready_unit" = "xno" ], [
  AC_MSG_ERROR([--with-ptp-wait-ready-unit requires a systemd unit name])
])
AC_SUBST([PTP_WAIT_READY_UNIT], [$ptp_wait_ready_unit])

setgcl_saved_prefix="$prefix"
setgcl_saved_exec_prefix="$exec_prefix"
if test "x$prefix" = "xNONE"; then
  prefix="$ac_default_prefix"
fi
if test "x$exec_prefix" = "xNONE"; then
  exec_prefix='${prefix}'
fi
eval setgcl_bindir="$bindir"
eval setgcl_bindir="$setgcl_bindir"
eval setgcl_sysconfdir="$sysconfdir"
eval setgcl_sysconfdir="$setgcl_sysconfdir"
prefix="$setgcl_saved_prefix"
exec_prefix="$setgcl_saved_exec_prefix"
AC_SUBST([SETGCL_BINDIR], [$setgcl_bindir])
AC_SUBST([SETGCL_SYSCONFDIR], [$setgcl_sysconfdir])

AC_CONFIG_FILES([
  Makefile
  src/Makefile
  src/setgcl/_config.py
  compl/Makefile
  config/Makefile
  systemd/Makefile
  systemd/setgcl@.service
  Dockerfiles/Makefile
  docs/Makefile
  tests/Makefile
  tests/mt/Makefile
  tests/ct/Makefile
  scripts/Makefile
  po/Makefile.in
  rpm/setgcl.spec
])

AC_OUTPUT
