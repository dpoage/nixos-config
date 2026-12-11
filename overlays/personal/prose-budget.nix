{
  writeShellApplication,
  coreutils,
  gawk,
  git,
  gnused,
}:

writeShellApplication {
  name = "prose-budget";
  runtimeInputs = [ coreutils gawk git gnused ];
  text = builtins.readFile ./prose-budget.sh;
}
