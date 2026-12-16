"""Utilities for option parsing scripts."""

import argparse
import yaml
import os

class OptionType:
  def __init__(self, default, parser=None, **kwargs):
    self.default = default
    self.type = parser or type(self.default)
    self.kwargs = kwargs

def option_parser(description, **kwargs):
  parser = argparse.ArgumentParser(description=description)
  parser.add_argument("--settings_yaml", default="none", required=False,nargs="+")

  for name in kwargs:
    default = kwargs[name]
    dtype = type(default)
    argparse_kwargs = {}
    if isinstance(default, OptionType):
      dtype = default.type
      argparse_kwargs = default.kwargs
      default = default.default
    elif isinstance(default, tuple):
      default, dtype = default
    parser.add_argument(
      f"--{name}", default=default,
      type=dtype, required=False,
      **argparse_kwargs
    )
  return parser

def parse_options(description, **kwargs):
  parser = option_parser(description, **kwargs)
  args = parser.parse_args()

  # Read settings from a user supplied settings
  if "settings_yaml" in args and getattr(args, "settings_yaml") not in ["none", None]:
      yaml_flags = parse_yaml(args.settings_yaml)

      # Check for unsupported settings
      mismatch = [k for k in yaml_flags if k not in args]
      if len(mismatch) > 0:
            raise KeyError(f"Found an unexpected setting in supplied yaml: {mismatch}")

      # Go through settings, compare type compat and set
      viable_settings = {}
      for setting, value in yaml_flags.items():
        default = type(parser.get_default(setting))
        # Check the default type and that they match
        if default == type(value):
            #setattr(args, setting, value)
            # Later yamls override earlier
            viable_settings[setting] = value
        else:
            raise TypeError(f"Mismatched types for {setting} - expected {default} object, got {type(value)}")
      # Unpack settings from yaml as new defaults
      # this is needed to make CLI flags first priority
      # We use the settings from yaml files to set new "defaults"
      # and then parse the args again - thus CLI inputs override the 
      # settings from yamls
      parser.set_defaults(**viable_settings)
      # args has now been updated to feature yaml settings
      # as the new defaults
      args = parser.parse_args()


  dump_settings(args)
  return args

def parse_yaml(path: list[str]):
    """
    Handle yaml file input for option parsing. Can handle
    multiple source files - the last one read takes priority.

    """
    cumulative_yaml_flag = {}
    for file in path:
        with open(file, 'r') as f:
            yaml_flags= yaml.load(f, Loader=yaml.SafeLoader)
            if yaml_flags is None:
                print(f"YAML file was supplied but empty. Is this on purpose? ({file})")
                continue
            # Check weirldy formed yamls 
            if not isinstance(yaml_flags, dict):
                raise TypeError(
                        f"{file} must contain a flat mapping of settings (setting: value) but seems misformed. Please check formatting"
                )
            cumulative_yaml_flag.update(yaml_flags)


    return cumulative_yaml_flag

def dump_settings(args):
    """
    Write the used settings to a yaml file for book keeping.
    The output path of the run is used.
    """
    print(f"Dumping settings to {args.out_path}/parameters.yaml")
    os.makedirs(f"{args.out_path}", exist_ok=True)
    with open(f"{args.out_path}/parameters.yaml", "w") as f:
        yaml.dump(vars(args), f)
