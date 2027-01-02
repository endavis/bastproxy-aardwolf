window.BENCHMARK_DATA = {
  "lastUpdate": 1798901993446,
  "repoUrl": "https://github.com/endavis/bastproxy-aardwolf",
  "entries": {
    "Benchmark": [
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "056893458c32848403b91b67c9ee97f5a65969ad",
          "message": "Initial commit",
          "timestamp": "2026-11-18T11:53:11Z",
          "tree_id": "a40ea1db7ce1f0f5856d67dd8a857a1d09bc1fbc",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/056893458c32848403b91b67c9ee97f5a65969ad"
        },
        "date": 1795002837014,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 9108338.99668735,
            "unit": "iter/sec",
            "range": "stddev: 1.5019524614571947e-8",
            "extra": "mean: 109.78950172624165 nsec\nrounds: 93844"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 9374739.51870515,
            "unit": "iter/sec",
            "range": "stddev: 1.2523114446468572e-8",
            "extra": "mean: 106.6696304473024 nsec\nrounds: 97848"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 6676205.9566930495,
            "unit": "iter/sec",
            "range": "stddev: 2.8768947662911143e-8",
            "extra": "mean: 149.78567265401347 nsec\nrounds: 70928"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 2417132.2763537345,
            "unit": "iter/sec",
            "range": "stddev: 9.172848084209408e-8",
            "extra": "mean: 413.7133949113074 nsec\nrounds: 186429"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 535539.7857463727,
            "unit": "iter/sec",
            "range": "stddev: 3.976935846666201e-7",
            "extra": "mean: 1.8672749002323275 usec\nrounds: 59638"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ad14b19a657c29915f140dba3ae870c203c4e1af",
          "message": "chore: configure the repository from pyproject-template (merges PR #3, addresses #2)\n\nRun the template's configure step for bastproxy-aardwolf, the home of the\nAardwolf plugins for bastproxy.\n\n- Package src/package_name becomes src/aardwolf. bastproxy loads user\n  plugins from $BASTPROXY_HOME/plugins/<dir>/, so linking\n  plugins/aardwolf to src/aardwolf gives plugin IDs plugins.aardwolf.*.\n- Distribution name bastproxy-aardwolf, author Bast, GitHub\n  endavis/bastproxy-aardwolf; uv.lock regenerated for the new name.\n- SECURITY.md contact set to the project address. Repository URLs,\n  the docs site URL and clone paths point at endavis/bastproxy-aardwolf\n  (configure filled them from the package name).\n- sync-exclude.toml lists the template paths configuration removes but the\n  template's own docs still name, so the doc-scanning tests accept them.\n- Template sync point recorded: 1494b033 (the commit this repo was\n  created from; its initial commit is identical to that tree).\n\nAddresses #2\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-18T12:08:23Z",
          "tree_id": "180a4fd14bf768313dd29e2471c4f0d44cc44fc7",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ad14b19a657c29915f140dba3ae870c203c4e1af"
        },
        "date": 1795003737941,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 13508628.623562759,
            "unit": "iter/sec",
            "range": "stddev: 7.981671434656308e-9",
            "extra": "mean: 74.02675933038276 nsec\nrounds: 140076"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 14005049.217488261,
            "unit": "iter/sec",
            "range": "stddev: 7.55371127918775e-9",
            "extra": "mean: 71.40281940254012 nsec\nrounds: 147776"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 10413489.378132455,
            "unit": "iter/sec",
            "range": "stddev: 1.1312290834418478e-8",
            "extra": "mean: 96.02929082541006 nsec\nrounds: 109987"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 3784061.050465753,
            "unit": "iter/sec",
            "range": "stddev: 3.243569382687476e-8",
            "extra": "mean: 264.26634947576156 nsec\nrounds: 190151"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 818034.0676969555,
            "unit": "iter/sec",
            "range": "stddev: 1.2095763504884015e-7",
            "extra": "mean: 1.2224429757740294 usec\nrounds: 88629"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f4b05922897a9ef48ef337ea3f7b1ec8be5dfbd2",
          "message": "feat: register the package as a bastproxy plugin source (merges PR #5, addresses #4)\n\nDepend on bastproxy through a direct git reference to its main branch,\nsince bastproxy is not on PyPI yet; a [tool.uv.sources] entry would\nleave the built wheel uninstallable, which wheel_check caught. uv.lock\npins the commit.\n\nRegister aardwolf = \"aardwolf\" in the bastproxy.plugins entry-point\ngroup, so bastproxy discovers the package and its plugins get\nplugins.aardwolf.* IDs. A test checks the entry point and bastproxy's\nsearch path for it, and the installation guide documents the\ndevelopment workflow.\n\nAddresses #4\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T13:57:00Z",
          "tree_id": "de070b46667d08e9691ff737025dc2ab34cccd6e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f4b05922897a9ef48ef337ea3f7b1ec8be5dfbd2"
        },
        "date": 1795096663844,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 16820846.91288535,
            "unit": "iter/sec",
            "range": "stddev: 5.577275944191737e-9",
            "extra": "mean: 59.45003870369722 nsec\nrounds: 169234"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 16973167.261015378,
            "unit": "iter/sec",
            "range": "stddev: 2.2320479894705266e-8",
            "extra": "mean: 58.91652304027183 nsec\nrounds: 176430"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 12838972.994965555,
            "unit": "iter/sec",
            "range": "stddev: 6.5053806763497035e-9",
            "extra": "mean: 77.88784978301007 nsec\nrounds: 130345"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 4625596.631606525,
            "unit": "iter/sec",
            "range": "stddev: 1.413473853439342e-8",
            "extra": "mean: 216.18832761314252 nsec\nrounds: 48075"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 878978.244849869,
            "unit": "iter/sec",
            "range": "stddev: 1.3818588076195455e-7",
            "extra": "mean: 1.1376845853230435 usec\nrounds: 91601"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c1b843e1fcd474677a71a9afcffd176c9159ccc0",
          "message": "chore: default BASTPROXY_HOME in .envrc and document it (merges PR #7, addresses #6)\n\nbastproxy will not import without BASTPROXY_HOME, so uv run bastproxy\nfrom this repo failed until each developer set it in .envrc.local.\n.envrc now defaults it to ~/bastproxy, as the bastproxy repo does,\nkeeping any value already set, and the installation guide documents\nthe requirement, the default and the override.\n\nAddresses #6\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T14:31:37Z",
          "tree_id": "f8c2b5d2dbc058b3cc5155e5d29af730b3ef6532",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/c1b843e1fcd474677a71a9afcffd176c9159ccc0"
        },
        "date": 1795098737125,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 8137686.608328219,
            "unit": "iter/sec",
            "range": "stddev: 1.1463503812190357e-8",
            "extra": "mean: 122.88504683586443 nsec\nrounds: 81348"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 8439912.841890687,
            "unit": "iter/sec",
            "range": "stddev: 1.1797107086280355e-8",
            "extra": "mean: 118.48463588825197 nsec\nrounds: 87789"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 5461545.7297058925,
            "unit": "iter/sec",
            "range": "stddev: 1.3079637772591247e-8",
            "extra": "mean: 183.09834788362204 nsec\nrounds: 56013"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 2051815.117396837,
            "unit": "iter/sec",
            "range": "stddev: 8.391043852950857e-8",
            "extra": "mean: 487.3733464195898 nsec\nrounds: 194138"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 461855.63527452823,
            "unit": "iter/sec",
            "range": "stddev: 1.8217844536133113e-7",
            "extra": "mean: 2.1651787347048335 usec\nrounds: 48384"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a6660b57c39365af3dc9cf5ee472337a017c81ca",
          "message": "feat: port the aardu helpers as a library module (merges PR #11, addresses #8)\n\nAdd aardwolf.libs.aardu with the class, reward and damage tables and\nactual_level, convert_level and parse_damage_line. It is a plain module,\nnot a plugin, so plugins import it directly.\n\nconvert_level fixes the old remort divisor (202 instead of 201), which\nmis-converted 45 totals in 1..4220. parse_damage_line no longer raises on\ndegenerate lines and always returns all five keys.\n\nAddresses #8\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T15:12:15Z",
          "tree_id": "749ccf32e6238ba192b5506b18117fbf4246a103",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a6660b57c39365af3dc9cf5ee472337a017c81ca"
        },
        "date": 1795101172362,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 11073232.612228477,
            "unit": "iter/sec",
            "range": "stddev: 1.0598622749911974e-8",
            "extra": "mean: 90.30786537398954 nsec\nrounds: 102313"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 10753738.600117326,
            "unit": "iter/sec",
            "range": "stddev: 1.0174754581102304e-8",
            "extra": "mean: 92.99091573502538 nsec\nrounds: 107957"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 8205445.150985274,
            "unit": "iter/sec",
            "range": "stddev: 1.3307683453266018e-8",
            "extra": "mean: 121.87029242160304 nsec\nrounds: 85493"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 2998631.7549640257,
            "unit": "iter/sec",
            "range": "stddev: 4.849850655458608e-8",
            "extra": "mean: 333.48542992802294 nsec\nrounds: 190549"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 596372.8834102348,
            "unit": "iter/sec",
            "range": "stddev: 1.2013925612745023e-7",
            "extra": "mean: 1.676803268253424 usec\nrounds: 61562"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "da1c45c4807e9cb931f80a81e0505fb32d58e8b5",
          "message": "feat: add the a102 plugin for telnet option 102 (merges PR #12, addresses #9)\n\nOwn option 102 through the generic telnet-option hook. Reference-counted\noption toggles (option.toggle) send on at 0->1 and off at 1->0, re-send\nthe counted state when the option is enabled or the MUD reconnects, and\naccept client toggles through the same counts. Two-byte MUD messages\nraise a per-message and a per-option event. payload.send wraps\ntelopt.send for raw payloads.\n\nAddresses #9\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T15:49:21Z",
          "tree_id": "2a0b2abe66bc9bce543768685b144b72389a1a74",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/da1c45c4807e9cb931f80a81e0505fb32d58e8b5"
        },
        "date": 1795103406909,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 7968809.708532444,
            "unit": "iter/sec",
            "range": "stddev: 2.6328231124715986e-8",
            "extra": "mean: 125.4892558080876 nsec\nrounds: 85529"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 8397866.898031898,
            "unit": "iter/sec",
            "range": "stddev: 1.4410658544629404e-8",
            "extra": "mean: 119.07785776342291 nsec\nrounds: 87474"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 5437409.025813367,
            "unit": "iter/sec",
            "range": "stddev: 1.3556459426762972e-8",
            "extra": "mean: 183.91112297284144 nsec\nrounds: 56297"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 2112540.967553275,
            "unit": "iter/sec",
            "range": "stddev: 8.670938919491199e-8",
            "extra": "mean: 473.3636011604502 nsec\nrounds: 198847"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 463298.18309945345,
            "unit": "iter/sec",
            "range": "stddev: 1.7095034889868726e-7",
            "extra": "mean: 2.158437128568095 usec\nrounds: 47990"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "93df27f6869c9ffd9e4d8fef6e6ac060d8c286c2",
          "message": "feat: add the connect plugin that detects first active (merges PR #13, addresses #10)\n\nAdd plugins.aardwolf.connect: a Press Return trigger, GMCP module setup\n(Char, Room, Comm, Group, Core, rawcolor on, group on), one-time package\nrequests, and first-active detection that sets character.active and so\nraises ev_libs.api_character_active. Exposes character.is.first.active.\n\nAddresses #10\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T15:57:52Z",
          "tree_id": "ca8f6364c698fb5bf7f4834e5038222f4c62dad1",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/93df27f6869c9ffd9e4d8fef6e6ac060d8c286c2"
        },
        "date": 1795103923322,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 12583486.213436441,
            "unit": "iter/sec",
            "range": "stddev: 9.434507466774544e-9",
            "extra": "mean: 79.46923317102825 nsec\nrounds: 130668"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 13141459.529641055,
            "unit": "iter/sec",
            "range": "stddev: 8.674740940954845e-9",
            "extra": "mean: 76.09504847954388 nsec\nrounds: 137893"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 9758907.827208407,
            "unit": "iter/sec",
            "range": "stddev: 1.0625686042518107e-8",
            "extra": "mean: 102.47048314278993 nsec\nrounds: 101647"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 3469942.2667702045,
            "unit": "iter/sec",
            "range": "stddev: 6.796437598590398e-8",
            "extra": "mean: 288.18923288046295 nsec\nrounds: 193912"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 772036.8458002092,
            "unit": "iter/sec",
            "range": "stddev: 1.332925969353295e-7",
            "extra": "mean: 1.2952749670431976 usec\nrounds: 83438"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "95f43acc179d877c52ec226ab91aadbf94c1bc15",
          "message": "fix: look up Aardwolf GMCP values with lower-case paths (merges PR #15, addresses #14)\n\nAardwolf sends lower-case GMCP package names (char.status, comm.quest)\nand gmcp.value.get is case-sensitive, so the capitalised paths the\nconnect plugin used (Char.Status.state, ...) always returned None and\nfirst active never fired. The paths are now lower-case, and the test\nstub resolves paths case-sensitively against Aardwolf-shaped data, so\na capitalised lookup misses as it does live.\n\nAddresses #14\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T16:55:51Z",
          "tree_id": "8b0cb15b4fca835fad7399c3bd27b1bda74bf40d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/95f43acc179d877c52ec226ab91aadbf94c1bc15"
        },
        "date": 1795107389469,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 9454294.61299162,
            "unit": "iter/sec",
            "range": "stddev: 1.7759657257624483e-8",
            "extra": "mean: 105.77203704080152 nsec\nrounds: 98864"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 9743513.965363797,
            "unit": "iter/sec",
            "range": "stddev: 1.0837228837804859e-8",
            "extra": "mean: 102.63237714389243 nsec\nrounds: 101277"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 6680685.649961958,
            "unit": "iter/sec",
            "range": "stddev: 4.2105083406979196e-8",
            "extra": "mean: 149.685234779112 nsec\nrounds: 73665"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 2578191.5082398355,
            "unit": "iter/sec",
            "range": "stddev: 1.0238156542601316e-7",
            "extra": "mean: 387.8687819752819 nsec\nrounds: 188751"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 560920.671820557,
            "unit": "iter/sec",
            "range": "stddev: 3.5193567943403796e-7",
            "extra": "mean: 1.78278328868562 usec\nrounds: 61222"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "866c2f68f80fc5cb2145f1218a42930d936f2735",
          "message": "feat: turn a102 option toggles off when the plugin unloads (merges PR #17, addresses #16)\n\nbastproxy now keeps a plugin-owned telnet option on with the MUD when\nits owner unregisters (endavis/bastproxy#586), so turning MUD-side\nfeatures off is the owning plugin's job.\n\na102 gets an uninitialize hook at priority 10, before the base hook that\nunregisters option 102. On a real unload, while option 102 is enabled,\nit sends \"off\" for every option with a count above 0. On a reload\n(is_reloading_f) it sends nothing: the counts are kept and the state is\nre-sent after the plugin loads again.\n\nAddresses #16\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-19T19:01:59Z",
          "tree_id": "c0970fc2c8b97750b3ebf4d1f8203f598f99adf0",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/866c2f68f80fc5cb2145f1218a42930d936f2735"
        },
        "date": 1795114966876,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_default",
            "value": 12659399.219157023,
            "unit": "iter/sec",
            "range": "stddev: 9.494751373471524e-9",
            "extra": "mean: 78.99269014968225 nsec\nrounds: 131528"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_with_name",
            "value": 12652687.213249132,
            "unit": "iter/sec",
            "range": "stddev: 9.426029624213433e-9",
            "extra": "mean: 79.03459424436416 nsec\nrounds: 135833"
          },
          {
            "name": "tests/benchmarks/test_bench_core.py::test_bench_greet_long_name",
            "value": 9444073.975859795,
            "unit": "iter/sec",
            "range": "stddev: 1.3007844713306183e-8",
            "extra": "mean: 105.88650645432492 nsec\nrounds: 99701"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_get_logger",
            "value": 3338079.7927677156,
            "unit": "iter/sec",
            "range": "stddev: 5.0737297874157104e-8",
            "extra": "mean: 299.5734260656682 nsec\nrounds: 194138"
          },
          {
            "name": "tests/benchmarks/test_bench_logging.py::test_bench_setup_logging",
            "value": 762012.9323636632,
            "unit": "iter/sec",
            "range": "stddev: 1.3369164684231353e-7",
            "extra": "mean: 1.3123136859346105 usec\nrounds: 83078"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "205a5821044bea6913b99fa8f7e2ea8b3c92fda3",
          "message": "chore: remove the template scaffold from src/aardwolf (merges PR #22, addresses #21)\n\n* chore: remove the template scaffold from src/aardwolf\n\nThe project template's example code (greet, the click CLI and the\ntemplate logging module) was never used by the Aardwolf plugins, which\nlog through bastproxy.libs.logger.\n\nRemoves src/aardwolf/core.py, cli.py and logging.py, the\nbastproxy-aardwolf console script, the click runtime dependency, the\nscaffold's tests and benchmarks, the examples/ tree, docs/usage/cli.md\nand docs/examples/add-a-feature.md. __init__.py keeps only __version__.\n\nA new benchmark of aardu.convert_level and parse_damage_line keeps the\nbenchmark job and test_benchmark_settings meaningful; that test now\ntargets it, with the maintainer's approval. The removed paths are in\nsync-exclude.toml so a template sync does not restore them, and the\ntemplate's own skill and ADR text that names them stays as is.\n\nAddresses #21\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* chore: finish removing the template scaffold from src/aardwolf\n\nThe first commit carried only the file deletions. This adds the rest of\nthe change: __init__.py without the scaffold imports, pyproject.toml and\nuv.lock without the console script and the click dependency, the mutmut\nselection, the aardu benchmark and the test_benchmark_settings target,\nthe sync-exclude entries, and the README, docs and nav updates.\n\nAddresses #21\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* chore: record the scaffold removal as a breaking change\n\nThe two previous commits remove the template scaffold's public API\n(aardwolf.greet, aardwolf.get_logger, aardwolf.setup_logging and the\naardwolf.core, aardwolf.logging and aardwolf.cli modules) and the\nbastproxy-aardwolf console script. This commit carries the footer.\n\nAddresses #21\n\nBREAKING CHANGE: aardwolf.greet, aardwolf.get_logger,\naardwolf.setup_logging, the aardwolf.core, aardwolf.logging and\naardwolf.cli modules, and the bastproxy-aardwolf console script are\nremoved. greet has no replacement; log through\nbastproxy.libs.logger.get_logger; the plugins load through bastproxy's\nbastproxy.plugins entry point.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-20T13:40:21Z",
          "tree_id": "bb78f34ea73e6392f94e1c46abc772e090eef507",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/205a5821044bea6913b99fa8f7e2ea8b3c92fda3"
        },
        "date": 1795182071103,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5097645.873481111,
            "unit": "iter/sec",
            "range": "stddev: 1.5171183554866766e-8",
            "extra": "mean: 196.16898168666117 nsec\nrounds: 53186"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 271176.0420769988,
            "unit": "iter/sec",
            "range": "stddev: 5.092415297324394e-7",
            "extra": "mean: 3.6876414020234725 usec\nrounds: 143679"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ce177d6a24174bc57b42d024dea41e1133e118be",
          "message": "docs: consolidate the plugin docs under one Plugins section (merges PR #23, addresses #18)\n\nThe plugin docs were split: docs/usage/plugins.md held the entry-point\noverview and the whole connect plugin, while a102 had its own page under\nPlugins.\n\nAdds docs/plugins/index.md (overview, loading, a table of plugins) and\ndocs/plugins/connect.md (moved from usage/plugins.md, laid out like\na102.md), and removes docs/usage/plugins.md. A new Adding a Plugin page\nstates the one-page-plus-index-row rule for new and migrated plugins.\n\nThe template's docs/usage/basics.md is rewritten, as the maintainer\nchose, into this project's usage page: running bastproxy with the\nplugins, loading them, and working against a local bastproxy checkout.\nREADME and docs/index.md links point at the new pages.\n\nAddresses #18\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-20T14:19:31Z",
          "tree_id": "756a03786fd55973e72d1b7b0433316d5aa859c4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ce177d6a24174bc57b42d024dea41e1133e118be"
        },
        "date": 1795184399829,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4287467.95593538,
            "unit": "iter/sec",
            "range": "stddev: 1.730640833004296e-8",
            "extra": "mean: 233.23789478487978 nsec\nrounds: 43872"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 221839.97146045614,
            "unit": "iter/sec",
            "range": "stddev: 4.988382196791122e-7",
            "extra": "mean: 4.507753915656512 usec\nrounds: 115434"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6dd88f5565011d403a60225fa5aba19b71bc6e33",
          "message": "feat: add a GMCP-backed total level helper to aardu (merges PR #25, addresses #24)\n\nThe old aardu.getactuallevel filled missing arguments from GMCP; the\nmigrated actual_level is pure, so each caller would have to read and\nconvert char.status.level and char.base.remorts/tier/redos itself.\n\nactual_level_from_gmcp(gmcp_get, level=None) reads those values through\na passed-in gmcp.value.get callable, converts each to int (0 when missing\nor not numeric, as the old code defaulted), and returns actual_level.\naardu still imports nothing from bastproxy.\n\nAddresses #24\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-20T15:28:38Z",
          "tree_id": "591ca37f19d4a25ae165ccf1743e34b68bf426b1",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/6dd88f5565011d403a60225fa5aba19b71bc6e33"
        },
        "date": 1795188561924,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5010935.544465211,
            "unit": "iter/sec",
            "range": "stddev: 1.5182192839150864e-8",
            "extra": "mean: 199.56353282263666 nsec\nrounds: 52417"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270276.31065427297,
            "unit": "iter/sec",
            "range": "stddev: 5.141434789280039e-7",
            "extra": "mean: 3.699917308991099 usec\nrounds: 143885"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6c57a662b6008fdf934ab675bb6f7a5dbd022b64",
          "message": "feat: migrate the statdb plugin from the old bastproxy (merges PR #31, addresses #26)\n\n* feat: migrate the statdb plugin from the old bastproxy\n\nAdd plugins.aardwolf.statdb, which records character stats, quests,\ncampaigns, global quests, levels and mob kills in SQLite and reports on\nthem with the old list, comp, quests, levels, cps, gqs and mobs\ncommands.\n\nThe schema is the old version 17 text, so a database from the old proxy\nopens without conversion once copied into the plugin's data directory;\ntables the plugin does not own are left alone. Migrations 13 to 17\nrebuild the changed tables, and older versions are refused. Storage goes\nthrough the core sqldb database.add API, so the bastproxy lock moves to\na core that has it.\n\nThe plugin imports no other plugin. It subscribes to the events the\nwhois, level, mobk, cp, gq and quest plugins will raise (#19, #20,\n#27-#30), records deaths from a trigger, and on GMCP char.status sends\none whois when there are no stats yet. Backups run at backupstart (UTC)\nand then every backupinterval.\n\nOld bugs fixed in the port: whois class names never matched the classes\ntable, the remort handler wrote a column that does not exist, finish\ntime checks compared an int with a string, the reports crashed on an\nunknown id or a row with no mobs, and SQL values were pasted into the\nstatement text instead of passed as parameters.\n\nAddresses #26\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: drop a nosec bandit never reads from the statdb test helper\n\nBandit skips tests/, so the comment suppressed nothing and failed the\nguard that keeps nosec comments where bandit reads them.\n\nAddresses #26\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-22T18:47:17Z",
          "tree_id": "96689b9877435fe9d687d6559602c3fd2ca6816c",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/6c57a662b6008fdf934ab675bb6f7a5dbd022b64"
        },
        "date": 1795373277924,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5795895.286379337,
            "unit": "iter/sec",
            "range": "stddev: 1.1728212566738642e-8",
            "extra": "mean: 172.53589835379762 nsec\nrounds: 59225"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 290472.36389960407,
            "unit": "iter/sec",
            "range": "stddev: 3.27765903485387e-7",
            "extra": "mean: 3.442668302674157 usec\nrounds: 156275"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "05e59c437faa8d9127141f7bc0784c0217390b29",
          "message": "feat: migrate the whois plugin from the old bastproxy (merges PR #32, addresses #28)\n\nAdd plugins.aardwolf.whois, which parses the output of the whois command\ninto a saved state and raises ev_plugins.aardwolf.whois_received with a\ncopy of it: the stat lines, powerups, GMCP name, level, tier, redos,\nrace, subclass and remorts, the sex from the header, the classes and the\ntotal level.\n\nA whois typed by a client starts the parse through a watch. A whois a\nplugin needs goes through the core command queue: the plugin registers a\nwhois command type whose before-send callback starts the parse, and the\nend line finishes the command so the queue moves on.\n\nstatdb now queues its automatic first whois that way when the whois\nplugin is loaded, and sends none otherwise, instead of sending it\nstraight to the MUD where the watch never sees it.\n\nFixed from the old plugin: missing GMCP values no longer raise, unknown\nclass names pass through, and subscribers get a plain copy rather than\nthe live saved state.\n\nAddresses #28\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-22T20:25:50Z",
          "tree_id": "ab8278adcdd9c5d9045c7e2eeabb168aa7458007",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/05e59c437faa8d9127141f7bc0784c0217390b29"
        },
        "date": 1795379189690,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2987588.431845061,
            "unit": "iter/sec",
            "range": "stddev: 5.0893911547651694e-8",
            "extra": "mean: 334.7181256095655 nsec\nrounds: 193088"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170545.98627832843,
            "unit": "iter/sec",
            "range": "stddev: 9.011242440847272e-7",
            "extra": "mean: 5.8635211641276355 usec\nrounds: 177305"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "201cc6856c05bd152d558f97593ac6db5d68086d",
          "message": "feat: migrate the quest plugin from the old bastproxy (merges PR #33, addresses #19)\n\nAdd plugins.aardwolf.quest, which turns Aardwolf's GMCP comm.quest\nmessages into ev_plugins.aardwolf.quest_* events (ready, start, killed,\ncomp, failed for fail and timeout, status, reset) and keeps the current\nquest in a saved state that survives a reload or restart.\n\nstart resets the state with the target, area, room, timer and the\ncharacter's actual level from GMCP; comp merges the GMCP reward fields\nin. Every event carries a plain copy, so subscribers cannot change the\nsaved state. A message that is not a dict, or has no or an unknown\naction, raises nothing. The quest_comp and quest_failed payloads carry\nthe keys statdb saves.\n\nAddresses #19\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-22T21:40:41Z",
          "tree_id": "d3abd6e369b08709d2d087abe748718d2336635e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/201cc6856c05bd152d558f97593ac6db5d68086d"
        },
        "date": 1795383670939,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3116686.6710297093,
            "unit": "iter/sec",
            "range": "stddev: 4.2580171216001534e-8",
            "extra": "mean: 320.8535555707992 nsec\nrounds: 199641"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 165970.91417267086,
            "unit": "iter/sec",
            "range": "stddev: 8.456250559319426e-7",
            "extra": "mean: 6.025152087549699 usec\nrounds: 172118"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "82efdd9a704700fc722a948cb56c8e4d087c7b4b",
          "message": "feat: migrate the level plugin from the old bastproxy (merges PR #34, addresses #20)\n\nAdd plugins.aardwolf.level, which follows level, powerup, superhero,\nremort and tier output and raises ev_plugins.aardwolf.level_gain with\nthe record of each (type, level, total level, gains, bonus and blessing\ntrains, bonus stats, start and finish times), plus level_hero,\nlevel_superhero, level_remort, level_tier and level_preremort. The\nrecord is saved and survives a reload or restart, and level_gain carries\nthe keys statdb saves.\n\nA record is collected until an empty line and finishes when trains were\ngained or a remort or tier completed. A tier is followed through GMCP\nchar.status state 2 then 3 and char.base, and a restart in the middle of\na tier picks it up again. GMCP state and level are read as numbers even\nwhen they arrive as strings.\n\nOld bugs fixed: the superhero loud trains group was empty, the gains\nline converted a group that does not exist, the finish guard made the\ntier branch unreachable, the char.base callback unregistered the wrong\nfunction, and the state 2 message called a misspelled API. A failed\nsuperhero no longer loses the previous finish time, and a disconnect\nturns the level triggers off.\n\ncodespell now ignores \"remorted\", which is Aardwolf's own text.\n\nAddresses #20\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-22T23:11:47Z",
          "tree_id": "8a9160a6288b96bb752f56f28d70d2191ae68736",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/82efdd9a704700fc722a948cb56c8e4d087c7b4b"
        },
        "date": 1795389145411,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2968549.8037545444,
            "unit": "iter/sec",
            "range": "stddev: 4.5752086277103724e-8",
            "extra": "mean: 336.86482158231814 nsec\nrounds: 198453"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170620.66487386872,
            "unit": "iter/sec",
            "range": "stddev: 8.987346499219525e-7",
            "extra": "mean: 5.8609547720333275 usec\nrounds: 178540"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b2194c9b2afec7fecde40a9e8337bf57168cbf72",
          "message": "feat: add the mobk plugin, which raises an event for each kill (merges PR #35, addresses #27)\n\nPort the mobk plugin from the old bastproxy as plugins.aardwolf.mobk.\nIt follows the combat output and GMCP char.status to build a kill\nrecord and raises ev_plugins.aardwolf.mobk_kill once per kill, when the\ncorpse is sacrificed or consumed, or on a slit, disintegrate or banish.\nstatdb already saves that event to the mobkills table.\n\nFixes from the old plugin: summed experience (123+45) is stored and the\nkill raised; the unused immunity handler and the unused instatext and\ninstaback settings are dropped; the blessing bonus no longer stops other\ntriggers on its line; debug echoes go to the log.\n\nAddresses #27\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-22T23:26:15Z",
          "tree_id": "d3dd57945dca4f83943e4277e3114151856385a7",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/b2194c9b2afec7fecde40a9e8337bf57168cbf72"
        },
        "date": 1795390009521,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4989814.927092794,
            "unit": "iter/sec",
            "range": "stddev: 1.857422703956487e-7",
            "extra": "mean: 200.40823449590908 nsec\nrounds: 56001"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 274526.6238133387,
            "unit": "iter/sec",
            "range": "stddev: 4.18832878144176e-7",
            "extra": "mean: 3.642633949703686 usec\nrounds: 146178"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bdf73ef6ea9280e0ebe8561ca91b65fabf16b88e",
          "message": "feat: add the cp plugin, which follows Aardwolf campaigns (merges PR #36, addresses #29)\n\nPort the cp plugin from the old bastproxy as plugins.aardwolf.cp. It\nqueues a campaign check through the core mudcmds plugin, reads the\ntarget mobs, rewards and completion, keeps its state in a\nPersistentDict, and raises cp_mobsorig, cp_mobsleft, cp_comp and\ncp_failed. A target kill is matched against the mobk plugin's\nmobk_kill event. statdb already saves cp_comp and cp_failed.\n\nFixes from the old plugin: a kill of the first mob in the list removes\nit; the level comes from actual_level_from_gmcp; cp_comp is raised at\nthe next prompt when neither line follows the completion summary.\nDebug echoes go to the log. cpcheck is added to the codespell ignore\nlist.\n\nAddresses #29\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-22T23:43:43Z",
          "tree_id": "b90deb4463ee4f3486464e4edaf02a6901208e8a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/bdf73ef6ea9280e0ebe8561ca91b65fabf16b88e"
        },
        "date": 1795391066664,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3084839.6547023607,
            "unit": "iter/sec",
            "range": "stddev: 5.205537142612677e-8",
            "extra": "mean: 324.16595737015206 nsec\nrounds: 195734"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 174332.42184602685,
            "unit": "iter/sec",
            "range": "stddev: 8.339591110281754e-7",
            "extra": "mean: 5.736167658378634 usec\nrounds: 180832"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bacef92912a563c3e754961bda132d65d02294c8",
          "message": "feat: add the gq plugin, which follows Aardwolf global quests (merges PR #37, addresses #30)\n\n* feat: add the gq plugin, which follows Aardwolf global quests\n\nPort the gq plugin from the old bastproxy as plugins.aardwolf.gq. It\nfollows declared, joined, started, cancelled, won and finished global\nquests from the MUD output, keeps its state and the mobs left in\nPersistentDicts and the joined and maxkills settings, and raises the gq\nevents. The plugin's own gq check goes through a core mudcmds command\ntype; a check typed by the client is seen by a watch. A target kill is\nmatched against the mobk plugin's mobk_kill event. statdb already saves\ngq_won, gq_completed and gq_done.\n\nFixes from the old plugin: the kill listener handles one kill per\nmob-dead line; a kill of the first mob in the list counts it down;\njoined resets to -1; the mobs left are always a list; the level comes\nfrom actual_level_from_gmcp. Debug echoes go to the log.\n\nAddresses #30\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: match only the joined gquest's win announcement\n\nThe gq_wonannounce trigger now starts at the beginning of the line,\ntakes a number for the gquest and a single word for the winner, and\nescapes the final period. The plugin raises gq_won only when the\nannounced gquest is the one joined.\n\nAddresses #30\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T00:05:10Z",
          "tree_id": "d798061751049e9acd74deb16cd507ded7047fac",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/bacef92912a563c3e754961bda132d65d02294c8"
        },
        "date": 1795392352396,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5150293.59178303,
            "unit": "iter/sec",
            "range": "stddev: 1.3983207224049932e-8",
            "extra": "mean: 194.16368837602525 nsec\nrounds: 53571"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270957.1151696478,
            "unit": "iter/sec",
            "range": "stddev: 5.413169830475275e-7",
            "extra": "mean: 3.6906209286067067 usec\nrounds: 144238"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fa52729263b2895296772732dbeabe4d07b624e7",
          "message": "fix: send a whois every time the character is first active (merges PR #42, addresses #41)\n\nThe whois plugin now queues a whois on ev_libs.api_character_active,\nand after load when the character is already active. Before, only\nstatdb queued one, and only when its database had no kills yet, so a\nhome that already held a whois sent none on later logins, including a\nnew character's.\n\nstatdb no longer queues the whois or listens to char.status and the\ndisconnect for it, and drops its plugins.core.mudcmds dependency. It\nstill saves whois_received. The statdb tests of the removed queue are\nremoved with it.\n\nAddresses #41\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T10:50:12Z",
          "tree_id": "7368f737fe53e9fc853480324693cd96f9583597",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/fa52729263b2895296772732dbeabe4d07b624e7"
        },
        "date": 1795431046124,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5165690.095711805,
            "unit": "iter/sec",
            "range": "stddev: 1.4085509716413194e-8",
            "extra": "mean: 193.58497731602796 nsec\nrounds: 53565"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 273498.963242719,
            "unit": "iter/sec",
            "range": "stddev: 4.573993457419754e-7",
            "extra": "mean: 3.6563209898259883 usec\nrounds: 144718"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d00e985ec70422e368ab904aca33ae7a41512ec0",
          "message": "chore: upgrade the locked bastproxy and document running against a local core (merges PR #47, addresses #46)\n\nMove the uv.lock pin of bastproxy from d6b01433 to 26be624f, which\nlets #bp.core.pluginm.load take several plugins or a whole package\n(bastproxy #724).\n\nThe docs now show loading the whole package with\n#bp.core.pluginm.load aardwolf, and describe running the proxy against\na local bastproxy checkout with uv run --with-editable ../bastproxy,\nwhich needs no lock bump. CI still uses the pinned commit, so a plugin\nchange that needs a newer core API moves the pin in its own PR.\n\nAddresses #46\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T11:03:50Z",
          "tree_id": "2d28166ef93178cc26edaf55ed704858cbbae5ea",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/d00e985ec70422e368ab904aca33ae7a41512ec0"
        },
        "date": 1795431864664,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3054146.0841135536,
            "unit": "iter/sec",
            "range": "stddev: 4.225695309722392e-8",
            "extra": "mean: 327.4237618172883 nsec\nrounds: 189754"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170486.13280617612,
            "unit": "iter/sec",
            "range": "stddev: 9.637151637496795e-7",
            "extra": "mean: 5.865579701645819 usec\nrounds: 177305"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4cf0abd4c5010279c44ecfbda4d60f5266837597",
          "message": "fix: describe every key the aardwolf events send (merges PR #48, addresses #43)\n\n* fix: describe every key the aardwolf events send\n\nwhois_received now carries the whois stat values under one described\nkey, stats, and statdb save_whois reads them from there. quest_status\ndescribes action and status, and quest_comp describes its keys. Tests\ncheck that each plugin's raised keys are a subset of its declared\narg_descriptions.\n\nAddresses #43\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: keep the save_whois parameter name\n\nStatStore.save_whois keeps its info parameter, so its signature does\nnot change; it flattens the nested stats into a local dict instead.\n\nAddresses #43\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T11:39:26Z",
          "tree_id": "1153588899508454a7ac3afc5ad8a86214fea6a8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4cf0abd4c5010279c44ecfbda4d60f5266837597"
        },
        "date": 1795434017243,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5135395.96848187,
            "unit": "iter/sec",
            "range": "stddev: 1.4014785480453849e-8",
            "extra": "mean: 194.72695117132724 nsec\nrounds: 53391"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 273908.38983678905,
            "unit": "iter/sec",
            "range": "stddev: 4.678803125840188e-7",
            "extra": "mean: 3.6508556769504565 usec\nrounds: 144426"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4a4d09b1e5d7b649b8e372beaab6469c7d37098a",
          "message": "feat: warn when a whois names a different character than the stats hold (merges PR #49, addresses #44)\n\nstatdb keeps one database per home with no character column. A whois\nfor a character whose name differs from the name already stored now logs\na warning and tells the client that a home holds one character. The\nwhois is still saved. The docs state the one-character-per-home rule.\n\nAddresses #44\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T11:48:48Z",
          "tree_id": "a5babb231839651702dcac7a93091f9d665fb917",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4a4d09b1e5d7b649b8e372beaab6469c7d37098a"
        },
        "date": 1795434565320,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4116225.340890472,
            "unit": "iter/sec",
            "range": "stddev: 1.6730756409428087e-8",
            "extra": "mean: 242.94102416260523 nsec\nrounds: 42132"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 223675.98585209178,
            "unit": "iter/sec",
            "range": "stddev: 4.400955921557234e-7",
            "extra": "mean: 4.4707526209865955 usec\nrounds: 115701"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e47c78114e9cfec3f7d7089207f43573b9f36875",
          "message": "fix: describe the completed and wait keys of quest_comp (merges PR #53, addresses #50)\n\nAardwolf's GMCP comm.quest completion message carries completed (the\nquests the character has completed) and wait (minutes until the next\nquest) as well as the reward keys. The plugin merges every key of the\nmessage into quest_comp, so the core warned about the two undescribed\nkeys on every completed quest. Both are now in arg_descriptions and\nthe quest docs.\n\nAddresses #50\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T13:08:50Z",
          "tree_id": "bbae9e33f1abf4fdbfeac7aa2b3d2302b1a99b78",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e47c78114e9cfec3f7d7089207f43573b9f36875"
        },
        "date": 1795439362185,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6011322.841245241,
            "unit": "iter/sec",
            "range": "stddev: 1.1727916323254298e-8",
            "extra": "mean: 166.35273573043546 nsec\nrounds: 62020"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 299052.070941585,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010084995094129154",
            "extra": "mean: 3.343899264270047 usec\nrounds: 155764"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f5226862f3a0380680cd59c2cce6da47e1692cdf",
          "message": "feat: add a mobk command that shows the last kill (merges PR #55, addresses #51)\n\nfeat: add a mobk last command that shows the last kill\n\nmobk keeps a copy of the last kill it raised, in memory only, and\n#bp.aard.mobk.last shows the mob, room, level, xp, gold, special-kill\nflags, fight time and damage table, or says there is none yet.\n\nAddresses #51\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T14:31:28Z",
          "tree_id": "ce47a850a344e85a57218352b3123aaeebf92d4a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f5226862f3a0380680cd59c2cce6da47e1692cdf"
        },
        "date": 1795444325855,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3088738.8613025425,
            "unit": "iter/sec",
            "range": "stddev: 4.6829424796739524e-8",
            "extra": "mean: 323.75673208524114 nsec\nrounds: 196503"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170791.9635954209,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010151825818130333",
            "extra": "mean: 5.855076427183902 usec\nrounds: 176992"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6b8999bdae1b357e4b75f357d4f1414e187cbab0",
          "message": "feat: add a statdb command that lists recent kills (merges PR #56, addresses #52)\n\nfeat: add a statdb mobkills command that lists recent kills\n\nAdd `#bp.aardwolf.statdb.mobkills`, which lists the last N rows of the\nmobkills table, newest first: time (UTC), name, level, total XP, gold,\nroom and the special-kill flags. `-c N` sets the count (default 10), and\nan empty table gives a message instead of an error. The query is\nparameterised.\n\nAddresses #52\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T14:41:53Z",
          "tree_id": "b6fc8ab74b7e46d97d2d4840ea2dd675912d64e6",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/6b8999bdae1b357e4b75f357d4f1414e187cbab0"
        },
        "date": 1795444949827,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3047066.4292748244,
            "unit": "iter/sec",
            "range": "stddev: 6.0406824270689e-8",
            "extra": "mean: 328.1845090059265 nsec\nrounds: 199641"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170711.72121943673,
            "unit": "iter/sec",
            "range": "stddev: 9.071292586716228e-7",
            "extra": "mean: 5.857828582927691 usec\nrounds: 176336"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "cbc8853837138d7a6e6ebd5bf051b51b559e7b4d",
          "message": "feat: add an aardwolf config plugin with a questmaster list (merges PR #58, addresses #57)\n\nplugins.aardwolf.config holds settings shared by the aardwolf plugins.\nIts first one is the list of questmasters, a read-only core list setting\nthat defaults to Commander Barcett and A QuestoR and is saved across\nrestarts.\n\n- #bp.aard.config.questmaster lists the names; add <name> and\n  remove <name> change one entry. Names may hold spaces and match\n  exactly, case included, as the questmaster's tell does.\n- The questmasters.get API returns a copy of the list.\n- ev_plugins.aardwolf.config_questmasters_changed carries the new list\n  whenever it changes; the load-time settings event is not passed on.\n\nAddresses #57\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T14:54:27Z",
          "tree_id": "af418628443a679a332c9b2fb228e463db43079f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/cbc8853837138d7a6e6ebd5bf051b51b559e7b4d"
        },
        "date": 1795445709611,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3971723.8401812566,
            "unit": "iter/sec",
            "range": "stddev: 1.623671139441319e-8",
            "extra": "mean: 251.77984176119438 nsec\nrounds: 41330"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 224312.39765344208,
            "unit": "iter/sec",
            "range": "stddev: 4.5081779348234974e-7",
            "extra": "mean: 4.4580683478091965 usec\nrounds: 116646"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b0d301b10c0dfed1c5dec8c2903460a902c6f2b2",
          "message": "fix: recognise a new campaign from any listed questmaster (merges PR #59, addresses #54)\n\n* fix: recognise a new campaign from any questmaster\n\nThe cp plugin started tracking a campaign only when Commander Barcett\ngave it. A newbie's questmaster, A QuestoR, sends the same\n\"Type 'campaign info' to see what you must kill.\" tell, so a campaign\nfrom it was never tracked or recorded in statdb.\n\nThe cp_new trigger now matches that tell from any sender. A spoofed tell\nfrom a player only queues a campaign check, which answers \"You are not\ncurrently on a campaign.\" and leaves tracking off.\n\nAddresses #54\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: only start a campaign from a known questmaster\n\nMatching the new-campaign tell from any sender let a player's tell, or\nan emote that names a questmaster after the player's name, clear the\ntracked campaign. The cp_new trigger is now built from the questmaster\nlist of plugins.aardwolf.config, each name escaped and anchored at the\nstart of the line, and is updated when that list changes. With an empty\nlist it matches nothing.\n\ncp now depends on plugins.aardwolf.config, and reads the list through\nits API and its changed event.\n\nAddresses #54\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T15:02:06Z",
          "tree_id": "98806bd2471105f1e71bc83a95e07ad620e3457f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/b0d301b10c0dfed1c5dec8c2903460a902c6f2b2"
        },
        "date": 1795446172570,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5106742.233697574,
            "unit": "iter/sec",
            "range": "stddev: 1.5171461370675454e-8",
            "extra": "mean: 195.81955662483927 nsec\nrounds: 53634"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 269984.793103966,
            "unit": "iter/sec",
            "range": "stddev: 4.7513852716200184e-7",
            "extra": "mean: 3.703912314849967 usec\nrounds: 144614"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7c8fb5ff9b13ffdbe11e58dd5dd9fbe4c2a0524f",
          "message": "feat: make the Aardwolf prompts end in %c (merges PR #61, addresses #60)\n\nAdd the promptfix plugin, ported from the MUSHclient prompt fixer. When the\ncharacter is first active, and whenever the MUD says \"Prompt set to\" or\n\"Battle prompt set to\", it requests the prompts over GMCP and changes any\nthat do not end in an unescaped %c with the prompt and bprompt commands,\ntelling the user. A result over 80 visible characters is not sent; the user\nis told to change it by hand. The autofix setting turns the fixer off.\n\nAddresses #60\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T17:05:44Z",
          "tree_id": "b5525f277ed9ab4464d945c8a490e6b8d18b7857",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/7c8fb5ff9b13ffdbe11e58dd5dd9fbe4c2a0524f"
        },
        "date": 1795453581502,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2869242.6410198817,
            "unit": "iter/sec",
            "range": "stddev: 9.441314421814638e-8",
            "extra": "mean: 348.5240271086124 nsec\nrounds: 199881"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 174740.1484311267,
            "unit": "iter/sec",
            "range": "stddev: 6.068417704875982e-7",
            "extra": "mean: 5.722783281222557 usec\nrounds: 183925"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bec99d995ebcfdc5e5bbe0dc9cc700aaef563333",
          "message": "feat: add Questor to the default questmasters (merges PR #63, addresses #62)\n\nQuestor also gives campaigns, and a campaign from it was not tracked\nuntil the name was added by hand. The default questmaster list, in the\nconfig plugin and in cp's copy for its trigger, is now Commander\nBarcett, A QuestoR and Questor. A home that already saved its list\nkeeps it.\n\nAddresses #62\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T17:44:23Z",
          "tree_id": "34aaf178eae4a8577ba2d3c7270e3dce0c443558",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/bec99d995ebcfdc5e5bbe0dc9cc700aaef563333"
        },
        "date": 1795455903128,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4536902.439699295,
            "unit": "iter/sec",
            "range": "stddev: 1.5262392542819255e-8",
            "extra": "mean: 220.4147021654448 nsec\nrounds: 47157"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 241191.08812348705,
            "unit": "iter/sec",
            "range": "stddev: 5.804794481118348e-7",
            "extra": "mean: 4.146090171822649 usec\nrounds: 126647"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1618784ab1316d78fa7aeb13f2fe434cbbaf6d05",
          "message": "feat: track campaigns from campaign info (merges PR #65, addresses #64)\n\ncp started tracking a campaign only on the questmaster's tell, so a\ncampaign was lost when the tell came from a questmaster not on the\nlist, or when the proxy or cp started mid-campaign. campaign check\ncould not recover it: it lists only the targets left.\n\ncp now reads campaign info, server output that lists the campaign's\nlevel, rewards and every target. It is queued as a second mudcmds\ncommand type: on the new-campaign tell, on a CAMPAIGN-mob kill while\ncp is off a campaign, and at load and first active ahead of the check.\n\n- A campaign cp is not on, or with a different Complete By, starts a\n  new state: the start time is now minus (7 days - Time Left), the\n  level comes from Level Taken, and the original targets from the\n  \"Find and kill\" lines. A target of count n is stored n times.\n- The campaign cp already tracks is left alone.\n- The not-on-a-campaign reply is assumed to match campaign check's; a\n  prompt fallback finishes the command if it does not.\n- The tell no longer clears the state, so a faked tell costs one\n  campaign info. completeby is added to the state and the comp/failed\n  payloads.\n\nAddresses #64\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T17:59:39Z",
          "tree_id": "49a71cfb32bae90659360aaae80ab641e0d03d84",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1618784ab1316d78fa7aeb13f2fe434cbbaf6d05"
        },
        "date": 1795456819552,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3769160.8060106994,
            "unit": "iter/sec",
            "range": "stddev: 3.6070841792848857e-8",
            "extra": "mean: 265.3110470652499 nsec\nrounds: 196387"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 208601.79009363567,
            "unit": "iter/sec",
            "range": "stddev: 7.182417611412775e-7",
            "extra": "mean: 4.79382271624384 usec\nrounds: 109195"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "74ef162cf5c376a0266723091b6e99ef237379d2",
          "message": "fix: store only the time a level was reached (merges PR #67, addresses #66)\n\nA level record's starttime was the previous record's finish time, so\neach row carried the time spent at the level before it. A record now\nstarts at the time its level or powerup was reached, as the original\nplugin stored it.\n\n- level: _start uses now; next_starttime and its fallback chain are\n  gone, so a failed superhero no longer leaks its time into the next\n  record\n- statdb: save_level no longer closes the previous row; finishtime\n  stays in the schema as -1 for new rows\n- report: time at a level is the gap to the next row's starttime,\n  using LEAD() over level_id before filtering, in the averages, the\n  levels list and the single-level view (finish, kills, xp per mob)\n- docs: level and statdb pages describe the new meaning\n\nOld databases already store starttime as the time reached, so no\nmigration is needed and their report values are unchanged.\n\nAddresses #66\n\nBREAKING CHANGE: aardwolf.level.libs no longer exports next_starttime.\nA record's starttime is now the time it was reached; use the current\ntime instead of calling it.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T19:22:58Z",
          "tree_id": "bde17e0ca886c2fd54cf6f996c063161d6b6e528",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/74ef162cf5c376a0266723091b6e99ef237379d2"
        },
        "date": 1795461823583,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3058135.9015775514,
            "unit": "iter/sec",
            "range": "stddev: 3.5996933705810416e-8",
            "extra": "mean: 326.99658621585326 nsec\nrounds: 199522"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 179007.98379538592,
            "unit": "iter/sec",
            "range": "stddev: 5.573661640700318e-7",
            "extra": "mean: 5.586343015533007 usec\nrounds: 185254"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0f2f91745a031deb01592a87d52cdb884312ba4b",
          "message": "feat: add the scanh plugin, which highlights targets in scan output (merges PR #69, addresses #68)\n\nPort the old bastproxy's scanh plugin. Between {scan} and {/scan}, a\nline naming a campaign, global quest or quest target is rewritten in\nthe target's colours with a (CP), (GQ) or (Quest) tag.\n\n- targets come only from the cp, gq and quest events, plus a read of\n  the cp mobs.left.get API at load when it exists\n- a disabled trigger group is on only while a scan is shown, and a\n  disconnect turns it off\n- six colour settings carry over with their old defaults\n\nOld bugs fixed: a name must end the line on a word boundary, so \"rat\"\nno longer matches \"pirat\"; a line keeps every matching tag; gq won\nand completed clear the targets; a killed quest target stops being\nhighlighted; the text colour settings say \"text color\"; debug output\ngoes to the log, not to clients; the cp event is the one source of\ncampaign targets.\n\nAddresses #68\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T20:03:40Z",
          "tree_id": "5d22aa70998ad93129f28cdcb80248a35d86a3a8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/0f2f91745a031deb01592a87d52cdb884312ba4b"
        },
        "date": 1795464262453,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3145741.415812051,
            "unit": "iter/sec",
            "range": "stddev: 4.5331056953602333e-8",
            "extra": "mean: 317.89008307342294 nsec\nrounds: 191976"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 175623.315171955,
            "unit": "iter/sec",
            "range": "stddev: 9.432327872509295e-7",
            "extra": "mean: 5.694004802385647 usec\nrounds: 181160"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a083405ddd1711333a72d14c25ccbb3c3fabb660",
          "message": "feat: hide all output of the campaign commands the cp plugin queues (merges PR #88, addresses #70)\n\nThe cp plugin omitted the target and time lines of the campaign info\nand check it queues itself, but the state line (\"You will have to\nlevel ...\"), the campaigns-completed count, the blank line and the\nprompt still reached the client. After a cp req that showed up as\nthree extra prompts and the state line.\n\nThe first omitted line of a queued info or check now opens a hide\nwindow. A watcher on the core's before-all-lines trigger hides every\nline through the next prompt, which is hidden too. The triggers still\nmatch the hidden lines, so the state line still updates cantake,\nneed to level and shtime. A check or info the player types is shown\nin full, because those groups are only on for queued commands.\n\nThe window closes on disconnect, and after 60 hidden lines with no\nprompt, so output is never hidden for good.\n\nAddresses #70\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T20:17:14Z",
          "tree_id": "c195ebf7695df00ecf98ca06d092663c96c6229d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a083405ddd1711333a72d14c25ccbb3c3fabb660"
        },
        "date": 1795465070813,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5796630.87907837,
            "unit": "iter/sec",
            "range": "stddev: 1.1042807476687904e-8",
            "extra": "mean: 172.51400354113875 nsec\nrounds: 58738"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 287150.4840757552,
            "unit": "iter/sec",
            "range": "stddev: 3.9346834930415797e-7",
            "extra": "mean: 3.4824945645440146 usec\nrounds: 153989"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b0d274f0a926fe2c42b313a6113508cb94e82e5f",
          "message": "feat: port itemu, skills, move and repop from the old bastproxy (merges PR #89, addresses #71, #72, #73, #85)\n\n* feat: port itemu as the aardwolf.libs.itemu library\n\nThe old itemu plugin held no state: five APIs returned constant tables\nand dataparse split a line by a fixed layout. It becomes a library\nmodule beside aardu, so the eq, itemid and itemkeep ports can import\nit; importing a library is allowed where importing a plugin is not.\n\n- the tables keep their old names as module constants, with\n  OBJECTTYPESREV and WEARLOCSREV for the reverse lookups\n- parse_item_data(line, layout, strip_color) splits comma layouts\n  (eqdata, tempmod, enchant) on commas and the rest on pipes, and\n  converts numbers to int; eqdata takes the colour stripper the\n  caller passes, as aardu takes its GMCP getter\n\nChanges from the old plugin: a short line or an unknown layout raises\nValueError instead of logging and returning a partial dict or None;\nthe dead invheader \"type\" branch is gone.\n\nAddresses #71\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add the move plugin, which raises an event on a room change\n\nPort the old move plugin as plugins.aardwolf.move. On each GMCP\nroom.info whose room number differs from the last one, it raises\nev_plugins.aardwolf.move_room with from, to and direction (the exit\nof the old room that leads to the new one, or \"unknown\").\n\nChanges from the old plugin:\n- the roominfo payload key, a copy of \"to\", is dropped\n- the last room is forgotten on disconnect, so a reconnect no longer\n  raises a move from the previous session's room\n- a room.info without a num is ignored instead of raising KeyError\n- the room is read from the event data, and seeded from the GMCP\n  cache when the plugin loads mid-session\n- the per-move echo is a debug log line; the room request on first\n  active is left to the connect plugin, which already sends it\n\nAddresses #73\nBatched in the PR for #71.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add the skills plugin, which tracks skills, spells and recoveries\n\nPort the old skills plugin as plugins.aardwolf.skills. It reads\n`slist` through the core mudcmds queue on first active and after a\nremort or tier, keeps the skills and recoveries in memory, follows the\n{affon}, {affoff}, {recon}, {recoff}, {skillgain} and {sfail} tags,\nand raises ev_plugins.aardwolf.skills_* events. The old APIs become\ndotted APIs (skill.get, skill.is.affected, spellups.get, skill.send,\n...); docs/plugins/skills.md maps old names to new ones.\n\nThe queued slist output is hidden from its {spellheaders} start tag\nto its end tag, with a cap, and a typed slist is shown. The a102\nSPELLUPTAGS and SKILLGAINTAGS options are requested while the plugin\nis loaded.\n\nOld bugs fixed: isbad called a misspelt API and always failed; tags\nfor an unknown skill number raised KeyError or TypeError; an unknown\nfail reason or target code raised KeyError; {/spellheaders} leaked to\nthe client; skills_affected_update was never raised although su and\naflags listen for it; the refresh echo named the wrong slist.\n\ncodespell now ignores \"uptodate\", the old event and API name.\n\nAddresses #72\nBatched in the PR for #71.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add the repop plugin, which announces area repops on a channel\n\nPort the old repop plugin as plugins.aardwolf.repop. On GMCP\ncomm.repop it fills the format setting with ${zone} and ${time} and\nsends \"<channel> <message>\" to the MUD. The channel (gt) and format\ndefaults are unchanged.\n\nChanges from the old plugin:\n- a comm.repop with no zone is skipped instead of raising KeyError\n- a blank channel sends nothing instead of \" <message>\"\n- the line goes straight to the MUD, so a proxy alias or #bp command\n  as the channel no longer expands; MUD aliases still work\n- the format setting is shown with its raw @ colour codes\n\nAddresses #85\nBatched in the PR for #71.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* docs: record the slist forms checked against Aardwolf\n\nThe skills page said its slist forms were inferred from the old\nregexes. Aardwolf's own `slist noprompt` and `slist spellup noprompt`\noutput now confirms them: {spellheaders noprompt} and\n{spellheaders spellup noprompt} start the blocks, the full list has a\n{recoveries noprompt} section and runs to about 680 lines, the\nspellup list ends at {/spellheaders}, and neither sends a prompt. A\ntyped `slist` starts with a bare {spellheaders} and stays visible.\nThe affect and recovery tags remain inferred.\n\nAddresses #72\nBatched in the PR for #71.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T20:46:24Z",
          "tree_id": "1251c8da40fb767331fb8cb803c30d7236ab6c54",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/b0d274f0a926fe2c42b313a6113508cb94e82e5f"
        },
        "date": 1795466818985,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2975623.984346827,
            "unit": "iter/sec",
            "range": "stddev: 4.649283662950671e-8",
            "extra": "mean: 336.06396683870923 nsec\nrounds: 197278"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170428.29882127786,
            "unit": "iter/sec",
            "range": "stddev: 8.958315648767612e-7",
            "extra": "mean: 5.867570156577487 usec\nrounds: 178572"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2d289ee2aa07d131f32906b4b4dcca19a855c288",
          "message": "fix: mark Aardwolf prompt lines so the cp hide window closes at them (merges PR #91, addresses #90)\n\n* fix: mark Aardwolf prompt lines so the cp hide window closes at them\n\nAardwolf sends no IAC GA or EOR after a prompt, so no MUD line ever\nreached the triggers with is_prompt set. cp's hide window (#70) could\nnot close at a prompt and ran to its 60-line cap, hiding the next\nqueued command's output (whois) and letting its last blank line and\nprompt through.\n\npromptfix now builds an anchored pattern from each prompt template it\ngets in GMCP char.prompts and marks matching MUD lines as prompts, at\npriority 30 on ev_to_client_data_modify, before the core waiters (40)\nand triggers (50) read the flag. The pattern comes from the last line\nof the template; colour codes are stripped, each %-code is a wildcard,\nliteral text is escaped, and only trailing Aardwolf flags such as\n*[NOEXP]* are allowed after it. A template that does not end in %c, or\nhas fewer than 3 fixed characters, gets no pattern, with one warning.\nPatterns are built even with autofix off and cleared on disconnect.\n\nEvery consumer of is_prompt works unchanged: cp's window, the core's\non_prompt triggers and prompt trigger. Clients now get IAC GA or EOR\nafter a marked prompt, as they would from a MUD that sends GA.\n\ncp keeps HIDE_MAX_LINES as a safety net and logs at warning level when\nthe cap ends a window, so a missed prompt shows in the log.\n\nAddresses #90\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: keep the prompt patterns from backtracking catastrophically\n\nEach %-code in a prompt template became a lazy .*? wildcard, and every\nMUD line is tested against the pattern. A line that nearly matched a\ntemplate with many codes made the regex try every split between the\nwildcards: with 12 codes, one 22-character near-miss line did not\nfinish within 60 seconds, which would freeze the proxy.\n\nA value now runs up to the first character of the fixed text after\nit and is possessive, so a near-miss fails in linear time. Adjacent\ncodes are merged into one value, the last value stops at Aardwolf's\n*[FLAG]* markers, and lines longer than MAX_PROMPT_LINE (400) are not\ntested. A value that contains the first character of the fixed text\nafter it now leaves its line unmarked; the docs say so.\n\nAddresses #90\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T21:42:32Z",
          "tree_id": "5ee91d8207705ab0e0d3df51d07433ce42222884",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2d289ee2aa07d131f32906b4b4dcca19a855c288"
        },
        "date": 1795470197395,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5125841.2702303035,
            "unit": "iter/sec",
            "range": "stddev: 1.5295797375513454e-8",
            "extra": "mean: 195.0899271516205 nsec\nrounds: 53124"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 269920.3142514231,
            "unit": "iter/sec",
            "range": "stddev: 5.077288943686773e-7",
            "extra": "mean: 3.704797109374022 usec\nrounds: 144467"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "544dd85b091d442b6ee2a74e29997f0f8e70c5b5",
          "message": "feat: hide all output of the whois the whois plugin queues (merges PR #93, addresses #92)\n\nThe whois plugin sends whois itself on first active and at load, but\nhid none of the output, so every login showed a whois the player\nnever asked for. The old plugin only parsed a whois the player typed.\n\nA queued whois (mudcmds runs the type's beforef only for a queued\ncommand) arms a hide flag. A new whoisstart trigger on the opening\n74-dash line opens a hide window when the flag is set: every line\nthrough the next marked prompt is hidden, the prompt included, using\nthe core before-all-lines trigger and line.send = False, as cp does.\nLines that arrive between the send and the reply stay visible. A\ntyped whois clears the flag and is always shown in full. The window\ncloses on disconnect, and after HIDE_MAX_LINES hidden lines with a\nwarning. Parsing and whois_received are unchanged.\n\nTwo existing assertions list the plugin's triggers and now include\nwhoisstart: test_after_load (the trigger set) and\ntest_single_class_typed_whois (the triggers enabled by a typed whois).\n\nAddresses #92\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T21:59:20Z",
          "tree_id": "90a5e5ff809934fdde861e2a6ba9f218c88382fd",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/544dd85b091d442b6ee2a74e29997f0f8e70c5b5"
        },
        "date": 1795471196408,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2568980.855606168,
            "unit": "iter/sec",
            "range": "stddev: 6.035011322313592e-8",
            "extra": "mean: 389.25942083910286 nsec\nrounds: 193837"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 150667.3111573087,
            "unit": "iter/sec",
            "range": "stddev: 0.0000025396505755239818",
            "extra": "mean: 6.637139750611997 usec\nrounds: 176679"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e6ebcb0665d8efc68b39b255a7f2f20266ac97c1",
          "message": "refactor: hide queued cp, slist and whois output through mudcmds (merges PR #95, addresses #94)\n\ncp, skills and whois each kept their own hide window on the\nbefore-all-lines trigger. They now pass hide_output, hide_start,\nhide_end and hide_max to plugins.core.mudcmds:type.add, and the core\nwindow (endavis/bastproxy#738, #740) does the hiding. Their\n_start_hiding, _hide_line and _stop_hiding, the hiding state and\nBEFORE_ALL_LINES_ID are removed.\n\n- cp: hide_start is an alternation of each group's omit trigger\n  regexes; the window closes at the first prompt after finish, or on\n  the prompt itself for an info that finishes there.\n- skills: the spellup slist gets its own type, slistspellup, so each\n  type closes at its own end tag ({/spellheaders} or {/recoveries}).\n- whois: the window opens at the first 74-dash line; the whoisstart\n  trigger is gone.\n- hide_max is HIDE_MAX_LINES + 1, since mudcmds counts the opening line.\n\nBehaviour changes:\n- A whois typed while a queued whois waits for its reply is hidden\n  until the queued one finishes or times out.\n- The cap warning now comes from plugins.core.mudcmds, at WARNING.\n- uv.lock moves the core from 26be624f to a55e622a, which also brings\n  the mudcmds command timeout (5s by default).\n\nTests drive a real core MUDCmdsPlugin window through\ntests/mudcmds_support.py.\n\nAddresses #94\n\nBREAKING CHANGE: aardwolf.cp.libs, aardwolf.skills.libs and\naardwolf.whois.libs no longer export BEFORE_ALL_LINES_ID. Use the core\ntriggers plugin's before-all-lines trigger id,\n\"t_plugins.core.triggers_beall\", or hide a queued command's output with\nmudcmds' hide_output.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T23:01:42Z",
          "tree_id": "9a924fb79600b0f44cc02ba11a24704d5d6e77f2",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e6ebcb0665d8efc68b39b255a7f2f20266ac97c1"
        },
        "date": 1795474950388,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3175816.742518827,
            "unit": "iter/sec",
            "range": "stddev: 5.464923752952101e-8",
            "extra": "mean: 314.8796297379781 nsec\nrounds: 196503"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 171631.99523170583,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010829470200383612",
            "extra": "mean: 5.826419477615374 usec\nrounds: 179180"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a99d039e2b1f1c20d5732ed3452e48b0448a016b",
          "message": "feat: port the eqdb plugin (merges PR #96, addresses #74)\n\nplugins.aardwolf.eqdb keeps identified items in a SQLite database\nthrough plugins.core.sqldb, with the old plugin's 18 tables kept word\nfor word so an old eqdb file opens as it is.\n\n- item.get returns an item by serial or identifier as a dict, with its\n  details; item.save takes a dict and replaces each detail it holds.\n  A wrong detail shape is refused before anything is written.\n- getitem shows an item; the old debug test command is dropped.\n- backupstart and backupinterval drive its own backups, rescheduled\n  when either setting changes.\n\nOld bugs fixed, listed in docs/plugins/eqdb.md: type details (weapon,\nlight, container and the rest) were never saved because the numeric\nitype was compared with names; backup setting changes were ignored;\nmissing flags or keywords crashed save and get; stale mods were kept;\nthe caller's enchant data was changed; SQL was built with %.\n\ncodespell ignores \"anid\", the old affectmod key column.\n\nAddresses #74\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-23T23:39:27Z",
          "tree_id": "1e402a431d86692e993c52ea059dc08e69dada5d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a99d039e2b1f1c20d5732ed3452e48b0448a016b"
        },
        "date": 1795477208636,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5137349.9204579815,
            "unit": "iter/sec",
            "range": "stddev: 2.0509092751890694e-8",
            "extra": "mean: 194.65288825621843 nsec\nrounds: 53721"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 272444.25148834486,
            "unit": "iter/sec",
            "range": "stddev: 4.878375362729854e-7",
            "extra": "mean: 3.6704756827757103 usec\nrounds: 144342"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2b1a1d77d1d54c52e80a581e5877ad0cc2fe3ada",
          "message": "feat: port the eq plugin's item tracking (merges PR #98, addresses #75)\n\n* feat: port the eq plugin's item tracking\n\nplugins.aardwolf.eq follows invmon, invitem and the eqdata, invdata,\nkeyring data and vault data blocks, and keeps worn items, inventory,\nkeyring, vault and bags in memory, one location per item. Items are\nplain dicts.\n\n- mudcmds types eq_worn, eq_inventory, eq_keyring, eq_vault and one\n  eq_container_<serial> per bag. A queued data command is hidden up to\n  and including the prompt after its end tag; a typed one is shown and\n  still parsed. Only a queued command starts command timing.\n- Events eq_worn, eq_removed, eq_inventory_added, eq_inventory_removed,\n  eq_put and eq_taken; fixed names with serial and container in the\n  payload replace the old per-serial event names.\n- APIs item.get, item.find.by.name, container.get, eq.worn.get (the\n  name mobk already calls), item.fetch, item.put, item.equip,\n  item.unequip and item.identify.add, which saves through eqdb's\n  item.save when eqdb is loaded.\n- Commands refresh, icache, get and put.\n\nThe eq and inv display commands follow in #97. The old bugs fixed are\nlisted in docs/plugins/eq.md.\n\nAddresses #75\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: end the eq vault read when the character has no vault\n\nAardwolf answers \"vault data\" with \"You do not have a vault. See 'help\nvault' for how to acquire one.\" instead of a vault block for a\ncharacter with no vault. The queued vault read then never finished:\nmudcmds timed it out after 5 seconds with a warning, and the answer\nwas shown. Seen on a live login in a bank room.\n\nA trigger on that line now records an empty vault and finishes the\neq_vault command, and the vault hide window also opens on it, so a\nqueued read hides the answer and its prompt. The old plugin had the\nsame gap, and the old queue had no timeout.\n\nAddresses #75\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: turn on Aardwolf's invmon tags from the eq plugin\n\nNothing is tracked without the {invmon} lines, and Aardwolf sends them\nonly when invmon is on for the character. The \"invmon\" command is a\ntoggle (\"You will now see inventory update tags.\"), so sending it could\nturn the tags off. eq instead asks the a102 plugin for option 102\nfeature 20, INVMONTAGS (TELOPT_INVMON_TAGS in Aardwolf's client\npackage), when it loads, and takes the request back when it unloads, as\nskills does for its tags.\n\n- a102: INVMONTAGS (20) is added to the option table and its docs.\n  test_a102_options pins the table size, so its two counts go from 24\n  to 25, and it now checks INVMONTAGS.\n- eq: depends on plugins.aardwolf.a102.\n\nAddresses #75\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: hide the invmon and invitem lines from the client\n\neq turns the invmon tags on, so at login Aardwolf sends an {invmon}\nline for each worn item, and the client saw them as raw text. The\neq_invmon and eq_invitem triggers now omit their lines: the plugin\nstill parses them, and other lines are shown. The old plugin showed\nthem.\n\nAddresses #75\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T00:56:28Z",
          "tree_id": "69f0cbc677cc5919913f72d8e72161688e782e75",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2b1a1d77d1d54c52e80a581e5877ad0cc2fe3ada"
        },
        "date": 1795481822038,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4465807.522723797,
            "unit": "iter/sec",
            "range": "stddev: 1.673097086202732e-8",
            "extra": "mean: 223.9236677603332 nsec\nrounds: 46936"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 232930.81811781967,
            "unit": "iter/sec",
            "range": "stddev: 5.734151461262923e-7",
            "extra": "mean: 4.293120198007402 usec\nrounds: 124844"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "52710d2afb74adb219eee0f3976e147c5da62310",
          "message": "feat: port the itemid plugin (merges PR #99, addresses #76)\n\n* feat: port the itemid plugin\n\nplugins.aardwolf.itemid identifies an item by queuing invdetails and\nidentify for its serial through mudcmds, parses both replies into one\nplain dict in eqdb's item shape, hands it to eq (and to eqdb when eq\ndoes not know the item), and raises ev_plugins.aardwolf.itemid_identified.\n\n- Both commands hide their output when queued, up to and including the\n  prompt after them; typed ones are shown and not parsed. Command timing\n  starts in beforef, which runs only for queued commands.\n- Replies are matched to serials through a queue of pending serials, and\n  an invheader for another serial is dropped. Tagged lines outside the\n  {invdetails} block (a fetch's {invmon}) are not read.\n- An item outside the inventory is fetched first and put back after,\n  and the event waits for eq's matching eq_put or eq_worn.\n- APIs item.identify, item.format and item.show; the id command shows\n  the item box, with -f to identify again and -d to read eqdb.\n- The cache is in memory and cleared on disconnect.\n\nThe old bugs fixed (the item box crashed for every item, Light and\nPortal never shown, zeros written into the item, a stale item reused,\nan identify that never ended stopping the queue, and more) are listed\nin docs/plugins/itemid.md. codespell ignores \"sav\", the Sav stat column.\n\nAddresses #76\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: keep eq's place keys out of identify merges and eqdb saves\n\neq keeps an item's place in \"container\" (a container id such as\n\"Inventory\"), while eqdb reads \"container\" as the container detail of a\nbag (capacity and so on) and wants a mapping. item.identify.add merged\nthe identify attributes into eq's cached item and saved that copy, so:\n\n- for any item with a place, eqdb's save refused the \"container\"\n  string (\"the container detail has the wrong shape\"), and\n  item.identify.add logged it and returned False;\n- an identify that carried a container detail overwrote eq's place.\n\nitem.identify.add now never overwrites container, origcontainer or\nhasbeenided in the cache, and the copy it saves to eqdb leaves those\nplace keys out before laying the attributes over it, so a container\ndetail is saved and a place string never is.\n\nBatched in the PR for #76, whose itemid port is the first caller.\n\nAddresses #76\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: unescape Aardwolf's colour codes in eq item names\n\nAardwolf sends the colour codes of an item name as text in invdata and\neqdata lines (@WGueldar's@w ...). The proxy's colour coded copy of the\nline escapes each literal @ as @@, so eq stored cname with @@W codes and\nits plain name kept @W codes; itemid's box showed them raw and eqdb\nwould have saved them.\n\nparse_item_line now turns @@ back into @ in cname, and name is cname\nwith the codes stripped.\n\nFound by the live check of the itemid port. Batched in the PR for #76.\n\nAddresses #76\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: show the item type and bag name in itemid's box\n\nA live check on a real character found two gaps in the itemid box:\n\n- {invheader} carries the item type as a name (Weapon), not a number.\n  parse_item_data kept the string, so the box had no Type line, a light\n  had no duration and eqdb's itype column got text. The invheader\n  layout now maps the name through OBJECTTYPESREV, in any case; an\n  unknown name stays text.\n- A bagged item's Location showed the bag's serial. It now shows the\n  bag's plain name from eq and the serial, and the bare serial when eq\n  does not know the bag.\n\ndocs/plugins/itemid.md drops the known gaps the live check confirmed.\n\nAddresses #76\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T09:49:16Z",
          "tree_id": "eefba147c9a9bd5a9843825e8b5ad2aa9d80c67d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/52710d2afb74adb219eee0f3976e147c5da62310"
        },
        "date": 1795513788523,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6167630.141550563,
            "unit": "iter/sec",
            "range": "stddev: 8.965358442976928e-9",
            "extra": "mean: 162.13683003835192 nsec\nrounds: 62720"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 314986.30377969274,
            "unit": "iter/sec",
            "range": "stddev: 2.857752987737414e-7",
            "extra": "mean: 3.174741212555764 usec\nrounds: 159745"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4b22ce7879cd5a876992bc98cadf01dbfc12ef05",
          "message": "feat: port the itemkeep plugin (merges PR #100, addresses #78)\n\n* feat: port the itemkeep plugin\n\nplugins.aardwolf.itemkeep keeps items of chosen types when they reach\nthe inventory. Each object type has a bool setting, off by default;\nwhen eq reports an item of an enabled type without K in its flags, the\nplugin queues \"keep <serial>\" through mudcmds.\n\n- It listens to eq_inventory_added, eq_taken and eq_removed, so items\n  taken from a bag, the vault or the keyring, and worn items taken off,\n  are kept too. The old plugin listened only to eq_inventory_added.\n- The keep is a hidden queued command type, itemkeep_keep. Its reply,\n  the note lines and {invitem} line after it, and the prompt are\n  hidden; a typed keep is shown. The reply patterns are the three\n  Aardwolf answers recorded on a live character.\n- Serials already sent a keep are skipped until disconnect.\n\nThe old bugs fixed (a setting for type \"none\", \"raw material\" not\nsettable, an IndexError on a bad itype, a visible plain send, and more)\nare listed in docs/plugins/itemkeep.md.\n\nAddresses #78\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* test: import the itemkeep plugin module after BASTPROXY_HOME is set\n\ntests/test_itemkeep_plugin.py imported the plugin module at collection,\nwhich imports bastproxy. Without BASTPROXY_HOME (as in CI) that import\nraised, and the half-imported bastproxy broke the entry point tests.\nThe module is now imported in the fixture after setenv, as the itemid\ntests do.\n\nAddresses #78\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T10:11:52Z",
          "tree_id": "c0ff98a337f1d918a8eaf677746b521ca2c39405",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4b22ce7879cd5a876992bc98cadf01dbfc12ef05"
        },
        "date": 1795515149438,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3085368.339427954,
            "unit": "iter/sec",
            "range": "stddev: 4.4154003666282877e-8",
            "extra": "mean: 324.11041081254047 nsec\nrounds: 186951"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 166295.31960774836,
            "unit": "iter/sec",
            "range": "stddev: 0.0000015294416334507054",
            "extra": "mean: 6.013398346740998 usec\nrounds: 177589"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "64881c0033b90abbe4b79e16563717902446ecbd",
          "message": "feat: port the eq plugin's eq and inv display commands (merges PR #101, addresses #97)\n\nplugins.aardwolf.eq gets the old display commands, built from its state\nby a pure table builder in eq/libs/_display.py.\n\n- eq [-n] [-c] [-s]: the worn table, each location coloured. Empty\n  optional slots are hidden, and shield and hold are hidden while a\n  second weapon is wielded.\n- inv [container] [-n] [-c] [-s] [-g]: the flag, level, serial and score\n  columns, identical items grouped as (  n) with the serial \"Many\".\n  Inventory adds the keyring count line and the vault count lines; the\n  vault shows \"not been refreshed\" until it is read. Container names\n  match in any case, and inv Worn shows the worn table.\n- EqState.vault_read records that the vault was read, so a character\n  with no vault sees an empty vault rather than \"not refreshed\".\n- Score shows \"Unkn\" unless identify merged one into the item.\n\nOld bugs fixed (vault counts compared as strings, a Python 2 print, a\nrefresh command that never existed in the unread-vault message, @x with\nno digits, the rule line never resetting its colour, debug output on\nevery run) are listed in docs/plugins/eq.md, and its \"Not ported yet\"\nsection is gone.\n\nAddresses #97\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T10:24:27Z",
          "tree_id": "74661b7c7b1bab1e9eca096eea8124f3e33d87d1",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/64881c0033b90abbe4b79e16563717902446ecbd"
        },
        "date": 1795515910629,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6018609.132317903,
            "unit": "iter/sec",
            "range": "stddev: 2.1209424455998233e-8",
            "extra": "mean: 166.15134460723442 nsec\nrounds: 61676"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 305489.6887847351,
            "unit": "iter/sec",
            "range": "stddev: 4.05902698101771e-7",
            "extra": "mean: 3.273432906943891 usec\nrounds: 158228"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1e9604b0cfdaf7255478ea2fea14011481eed3bd",
          "message": "feat: port the iceage plugin (merges PR #102, addresses #84)\n\nPort plugins/aardwolf/iceage.py from the old bastproxy as\nplugins.aardwolf.iceage. Two triggers match the Ice Age and reboot\ncountdown lines and raise ev_plugins.aardwolf.iceage_iceage and\nev_plugins.aardwolf.iceage_reboot, each carrying the minutes left.\n\nOld bugs fixed: the events dropped the captured minutes, the reboot\nminutes were group 2 behind an optional group, and \\d* matched an empty\nnumber. Each change is listed in docs/plugins/iceage.md.\n\nAddresses #84\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T10:36:25Z",
          "tree_id": "b971416eafd82d4b7c5ae6b600218851c7ff8edb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1e9604b0cfdaf7255478ea2fea14011481eed3bd"
        },
        "date": 1795516628109,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3838441.057811573,
            "unit": "iter/sec",
            "range": "stddev: 3.168641191654072e-8",
            "extra": "mean: 260.5224321381489 nsec\nrounds: 198492"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 222191.11040105752,
            "unit": "iter/sec",
            "range": "stddev: 5.550405666316463e-7",
            "extra": "mean: 4.500630102594962 usec\nrounds: 114917"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9f7784ca49f93e9e53575270c6f6f04356fae813",
          "message": "feat: port the idle plugin (merges PR #103, addresses #86)\n\nAdd plugins.aardwolf.idle: when Aardwolf says \"Your eyes glaze over.\"\nthe plugin sends look so an idle character is not disconnected.\n\nChanges from the old plugin: the regex escapes the dot, the trigger\nevent is event_t_plugins.aardwolf.idle_glaze, and look goes straight to\nthe mud instead of through proxy command processing. The look output\nstays visible, as before.\n\nAddresses #86\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T10:41:46Z",
          "tree_id": "19cdace4bf9f55cea6ebaf5425e313b68fabb51e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9f7784ca49f93e9e53575270c6f6f04356fae813"
        },
        "date": 1795516943885,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3094657.315872542,
            "unit": "iter/sec",
            "range": "stddev: 4.432294131675068e-8",
            "extra": "mean: 323.1375554478958 nsec\nrounds: 189394"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 171023.45149457856,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011368578321724597",
            "extra": "mean: 5.847151319079185 usec\nrounds: 180506"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "919659507e87923858a2a7c5535ae22ee2549b7f",
          "message": "feat: port the aarch plugin (merges PR #104, addresses #77)\n\n* feat: migrate the aarch plugin from the old bastproxy\n\nAdd plugins.aardwolf.aarch with the need [filter] command, which counts the\nAarchaeology items and pamphlets in eq's cache and lists the pieces still\nneeded. It reaches eq only through the item.find.by.name API.\n\nFixes old bugs: case-sensitive filter, pamphlet parse crash, misleading\nheader with a filter, silent unknown names, fragile name matching, the\nAarcheology spelling and the single-word filter. Each change is listed in\ndocs/plugins/aarch.md.\n\nAddresses #77\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* docs: record that Aardwolf's help confirms the aarch piece table\n\nhelp aarchaeology-rewards on a live character lists each piece with its\npamphlet number. The 50 names match the plugin's table and pamphlet #N\nis piece N, so the docs no longer ask the maintainer to confirm it.\n\nBatched in the PR for #77.\n\nAddresses #77\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T11:00:01Z",
          "tree_id": "04b7e45e44c4baee39433eba7bd4e47271526f8e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/919659507e87923858a2a7c5535ae22ee2549b7f"
        },
        "date": 1795518032428,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6138484.191707684,
            "unit": "iter/sec",
            "range": "stddev: 1.0794515174210132e-8",
            "extra": "mean: 162.90666698317372 nsec\nrounds: 63168"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 312528.9756418348,
            "unit": "iter/sec",
            "range": "stddev: 2.8292104096290346e-7",
            "extra": "mean: 3.1997033169366746 usec\nrounds: 160540"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9df7bc4ab58b5c7d3492543e5ce2ec613f296496",
          "message": "feat: port the daily plugin (merges PR #105, addresses #83)\n\n* feat: port the daily plugin\n\nAdd plugins.aardwolf.daily: raises ev_plugins.aardwolf.daily_available\nwhen the daily blessing can be received, arms a one-time timer from the\nwait line, and adds the next command. Fixes old bugs (unescaped dots,\nempty numbers, shape-locked wait regexes, stale next time, zero-second\ntimer, unguarded timer removal, check without an active character).\n\nAddresses #83\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* docs: record the daily reply seen on a live character\n\nOn a live character, daily answered with the time of the last blessing\nand \"You can receive a new daily blessing in 56 minutes and 47 seconds.\"\nThe wait line matched and next showed the right time. The docs show that\nreply and say which lines are still unseen.\n\nBatched in the PR for #83.\n\nAddresses #83\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T11:27:32Z",
          "tree_id": "002b1f348bd212db53015cff1adf6f4929c4ea92",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9df7bc4ab58b5c7d3492543e5ce2ec613f296496"
        },
        "date": 1795519693072,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3035354.032649955,
            "unit": "iter/sec",
            "range": "stddev: 4.725931273541471e-8",
            "extra": "mean: 329.450861165928 nsec\nrounds: 198060"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170610.71758761996,
            "unit": "iter/sec",
            "range": "stddev: 0.000001108339166496714",
            "extra": "mean: 5.861296489104991 usec\nrounds: 177305"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2e3ba79d0a9ed5677fa64f87d1aa7fda173c3ea1",
          "message": "feat: port the afk plugin (merges PR #106, addresses #87)\n\n* feat: migrate the afk plugin from the old bastproxy\n\nAdd plugins.aardwolf.afk. When the last client that can play leaves, it\nsets an AFK title and keeps tells received over GMCP comm.channel; when a\nclient logs in it restores the user's title and reports the queued tells.\nCommands: show, clear, toggle. The title sends are hidden queued mudcmds.\nOld bugs and changes are listed in docs/plugins/afk.md.\n\nAddresses #87\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: restore an empty title when afk ends\n\nA live check found that a character with no title kept the AFK title\nafter AFK ended: the plugin skips an empty remembered title (so it\nnever sends a bare \"title \"), and it only learned the title from titles\ntyped through the proxy.\n\nWhen AFK turns on, the plugin now reads the current title with a hidden\nqueued \"title\" (\"Your title is: <title>\", empty for no title), then sets\nthe AFK title. When AFK ends it sends \"title <title>\", or \"title clear\"\nwhen the title was empty or the read timed out. \"Your title is\ncleared.\" finishes the queued command. The texts were captured on a\nlive character and are marked confirmed in docs/plugins/afk.md.\n\nBatched in the PR for #87.\n\nAddresses #87\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T11:34:37Z",
          "tree_id": "ba499bdfd91ea70e72bade652adfc3b7258faf8b",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2e3ba79d0a9ed5677fa64f87d1aa7fda173c3ea1"
        },
        "date": 1795520107858,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5980566.105031691,
            "unit": "iter/sec",
            "range": "stddev: 3.2593874108319334e-8",
            "extra": "mean: 167.20825126548803 nsec\nrounds: 60478"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 304398.30444988766,
            "unit": "iter/sec",
            "range": "stddev: 3.494262796269184e-7",
            "extra": "mean: 3.285169415799514 usec\nrounds: 159262"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4ac1f838538312e59a8461450c35f6996c78b326",
          "message": "feat: port the aflags plugin (merges PR #107, addresses #79)\n\n* feat: port the aflags plugin\n\nKeep the character's affect flags from a hidden queued `aflags`, refresh\nthem when the skills plugin reports an affect change, and raise\nev_plugins.aardwolf.aflags_diff with the flags added and removed. Adds\nthe flag.check API and the refresh, check and list commands, tests, and\ndocs/plugins/aflags.md with the old bugs fixed.\n\nAddresses #79\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* docs: record the aflags output seen on a live character\n\nA live character with one affect answered a queued aflags with\n\"Affect Flags: detecthidden\", two blank lines and the prompt, and the\nproxy hid all of it from the client. The docs now show that output and\nkeep only the long-list wrapping and the no-flags output as unconfirmed.\n\nBatched in the PR for #79.\n\nAddresses #79\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T11:41:32Z",
          "tree_id": "98597ed647db7175f4ee5657261afeabb0c4c5c5",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4ac1f838538312e59a8461450c35f6996c78b326"
        },
        "date": 1795520530882,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3853077.053896249,
            "unit": "iter/sec",
            "range": "stddev: 3.419018495112964e-8",
            "extra": "mean: 259.53283207476875 nsec\nrounds: 193874"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 222393.53469597964,
            "unit": "iter/sec",
            "range": "stddev: 4.947378266222987e-7",
            "extra": "mean: 4.496533594679529 usec\nrounds: 115301"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9ebcfc5543f13b4cf568c227b7bb04052b80f4e2",
          "message": "feat: port the ct plugin (merges PR #108, addresses #81)\n\n* feat: port the ct plugin\n\nAdd plugins.aardwolf.ct, the combat tracker of the old bastproxy. After each\nmob kill it queues a table of the damage done by damage type, with hits,\nmisses, time and xp, and shows it on the next empty line. It listens to the\nmobk kill event and imports no other plugin.\n\nThe port fixes the Python 2 only key sort and integer division, the error on\na kill with no damage, a dead key skip, and unescaped mob names.\n\nAddresses #81\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: count critical hits in mobk's damage\n\nAardwolf marks a critical hit with a leading \"*\":\n\"*Your stab ERADICATES a lazy pupil. [40]\". mobk's damage triggers were\nanchored on \"^Your \" and \"^[n] Your \", so a crit never reached the\nkill's damage, and on a live character ct printed an empty table for a\nkill whose only hit was a crit. aardu.parse_damage_line also kept the\n\"*\" in the damage type (\"*Your stab\").\n\nBoth triggers now accept an optional \"*\" before the hits bracket or\nbefore \"Your\", and parse_damage_line strips it. Tested with the two\nlines captured live.\n\nBatched in the PR for #81, whose ct port showed the gap.\n\nAddresses #81\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T13:10:51Z",
          "tree_id": "55f274164d54ac5c21f69a9c8b2bd5afe4dd68ed",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9ebcfc5543f13b4cf568c227b7bb04052b80f4e2"
        },
        "date": 1795525886220,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3144820.323990414,
            "unit": "iter/sec",
            "range": "stddev: 5.172583751537467e-8",
            "extra": "mean: 317.9831904453974 nsec\nrounds: 192716"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 168735.4783501897,
            "unit": "iter/sec",
            "range": "stddev: 8.71174062015769e-7",
            "extra": "mean: 5.926435920752975 usec\nrounds: 176679"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "55b9bce81c94b62d3f8927b8a0abeceea3e76d1c",
          "message": "feat: migrate the statmn plugin from the old bastproxy (merges PR #109, addresses #82)\n\n* feat: migrate the statmn plugin from the old bastproxy\n\nAdd plugins.aardwolf.statmn: totals of quests, campaigns, global quests\nand mob kills over a recent window, read through the statdb stats.select\nAPI, plus a one-line message for each quest, campaign, gquest and level\ncompletion. Port of the old plugin on the new core APIs and events; ten\nold bugs are fixed and listed in docs/plugins/statmn.md.\n\nAddresses #82\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: keep the statmn timed report off by default\n\nThe port started the report timer at load with the 5-minute default, so\na StatMonitor report would print every 5 minutes. In the old plugin the\ntimer only started after \"show\" was changed, so in practice no timed\nreport appeared. The maintainer chose to keep it off: \"show\" now\ndefaults to 0, a saved non-zero value still starts the timer at load,\nand \"rep\" is unchanged.\n\nAddresses #82\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T13:14:46Z",
          "tree_id": "0fd048180f6298357716084ab3601f2d294e2436",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/55b9bce81c94b62d3f8927b8a0abeceea3e76d1c"
        },
        "date": 1795526122371,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3055368.590786986,
            "unit": "iter/sec",
            "range": "stddev: 4.237109555770339e-8",
            "extra": "mean: 327.2927538154816 nsec\nrounds: 196117"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 174538.22234095426,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010572505693739915",
            "extra": "mean: 5.729404061687619 usec\nrounds: 178891"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c1cfdb778125967a2de2917226ef84b2fe6715e7",
          "message": "feat: port the su plugin (merges PR #110, addresses #80)\n\n* feat: port the su plugin\n\nAdd plugins.aardwolf.su, which recasts the spellups in its list when\nthey wear off. It casts only while enabled (default on, as in the old\nplugin), connected, with an active character in GMCP state 3 and the\nskills up to date, and never while a cast is pending, the room is\nnocast or mana or moves ran out. It reaches skills and move through\ntheir APIs and events only.\n\nOld bugs fixed and listed in docs/plugins/su.md: rem all returned\nnothing and never saved, nomoves recorded the mana, a cast with no\nreply stopped casting for good, transient state was saved in settings,\nen and dis never synced, and a few messages and loops.\n\nAddresses #80\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* docs: record the su texts confirmed on a real character\n\nA live check on Aardwolf with Underwater breathing (sn 333) confirmed\n\"cast 333\", \"{sfail}333,0,1,-1\" for a lost concentration (the plugin\ncast again) and \"{affon}333,300\" when the spell took hold (the wait\nended and the list showed it affecting). The other tags, fail codes 2\nto 12 and the char.vitals keys stay listed as unconfirmed.\n\nAddresses #80\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T13:26:10Z",
          "tree_id": "0bb1c547f715f97c6ca38ed291734964e1963c8d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/c1cfdb778125967a2de2917226ef84b2fe6715e7"
        },
        "date": 1795526827329,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5086685.127333821,
            "unit": "iter/sec",
            "range": "stddev: 1.6238239411673173e-8",
            "extra": "mean: 196.59168495144277 nsec\nrounds: 53141"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 266149.9015845512,
            "unit": "iter/sec",
            "range": "stddev: 5.130550839181077e-7",
            "extra": "mean: 3.7572811188221213 usec\nrounds: 141024"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9a7d1950b0e41ba3ba38710b74b13e674a659af9",
          "message": "chore: update the bastproxy core pin in uv.lock (merges PR #113, addresses #111)\n\nMove the bastproxy pin from a55e622a to 9acaff5e, which sends plugin\noutput after the MUD packet that triggered it (endavis/bastproxy#747).\nOnly the bastproxy entry in uv.lock changes.\n\nAddresses #111\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T13:44:47Z",
          "tree_id": "cf52608ee5c6d295cfa2da2a8a0a82510e4a5933",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9a7d1950b0e41ba3ba38710b74b13e674a659af9"
        },
        "date": 1795527923580,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6011541.602817084,
            "unit": "iter/sec",
            "range": "stddev: 1.9140042647945676e-8",
            "extra": "mean: 166.34668211085614 nsec\nrounds: 61943"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 298863.7890815225,
            "unit": "iter/sec",
            "range": "stddev: 6.748406523082505e-7",
            "extra": "mean: 3.346005894769758 usec\nrounds: 157258"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3477b8441b3a402e8d6f58bc114c0b513b57a528",
          "message": "refactor: rename the shared libs package to _libs (merges PR #114, addresses #112)\n\nRename src/aardwolf/libs (aardu, itemu) to src/aardwolf/_libs so the\nleading underscore marks it as not a plugin and it no longer shares a\nname with each plugin's own libs/ subpackage. Per-plugin libs/ packages\nare unchanged. Imports, tests and docs updated. No behaviour change.\n\nAddresses #112\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T13:54:11Z",
          "tree_id": "d2052b482fec139712f7b038950102419bc73968",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/3477b8441b3a402e8d6f58bc114c0b513b57a528"
        },
        "date": 1795528489853,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5020017.401193957,
            "unit": "iter/sec",
            "range": "stddev: 1.588063669818752e-8",
            "extra": "mean: 199.2024967407804 nsec\nrounds: 52925"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 264757.9735673069,
            "unit": "iter/sec",
            "range": "stddev: 9.312751778844442e-7",
            "extra": "mean: 3.7770344988147437 usec\nrounds: 141744"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e5554dcc401fe1b138625cabb63c556b2924a8c4",
          "message": "chore: synchronize with pyproject-template f641847 (merges PR #116, addresses #115)\n\n* chore: synchronize with pyproject-template 62ef0c9\n\nSyncs from 1494b03 to 62ef0c9. Syncs the following template improvements:\n- endavis/pyproject-template#1270 (project name and repo URLs built from the PyPI and repo names when configuring)\n- endavis/pyproject-template#1271, #1276 (documented-path checks)\n- endavis/pyproject-template#1273, #1277 (mutmut config checks for files mutmut does not copy)\n- endavis/pyproject-template#1279 (test_docs_dev_sync scans committed markdown only)\n- endavis/pyproject-template#1281, #1310 (branch checks judged where git runs, following only an unconditional cd chain)\n- endavis/pyproject-template#1286 (portable-tests rule)\n- endavis/pyproject-template#1289 (doit stdout and stderr in UTF-8)\n- endavis/pyproject-template#1290 (.gitattributes with LF line endings)\n- endavis/pyproject-template#1294 (test git fixtures isolated from global config)\n- endavis/pyproject-template#1295, #1296, #1309 (doit guard without a POSIX shell, Windows CI doit steps)\n- endavis/pyproject-template#1298 (publish token via UV_PUBLISH_TOKEN)\n- endavis/pyproject-template#1300, #1303, #1304, #1307 (shipped tooling type-clean under variant mypy configs)\n\nThe aardwolf names are kept in the merged files. Dev-dependency floors\nraised to the template's (ruff, pymdown-extensions, types-pyyaml) and\nuv.lock relocked (specifiers only).\n\nAddresses #115\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* chore: synchronize with pyproject-template f641847\n\nMoves the sync point from 62ef0c9 to f641847 for\nendavis/pyproject-template#1312: the protected-branch merge check judges\nevery merge in a command. The hook and its test are taken as is.\n\nAddresses #115\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T18:39:22Z",
          "tree_id": "ddfd9f654b85c27bc8a80b83ba82dd5e4c043bb5",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e5554dcc401fe1b138625cabb63c556b2924a8c4"
        },
        "date": 1795545600435,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2525031.393563663,
            "unit": "iter/sec",
            "range": "stddev: 4.7025571175536507e-8",
            "extra": "mean: 396.0346800237861 nsec\nrounds: 177905"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 164940.66835962987,
            "unit": "iter/sec",
            "range": "stddev: 0.000001433985805374138",
            "extra": "mean: 6.062786151803636 usec\nrounds: 174521"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6aaa4e2119b508c4cd807eba9ddc6fec900860fb",
          "message": "feat: add the Aardwolf mapper adapter (merges PR #122, addresses #118)\n\n* chore: update the bastproxy core pin in uv.lock\n\nMove the bastproxy pin from 9acaff5e to 02fd7e92. That commit adds the\ncore mapper plugins.client.mapper (endavis/bastproxy#755 and #757), and\nalso brings the startup gc freeze (endavis/bastproxy#759). Only the\nbastproxy entry in uv.lock changes.\n\nAddresses #118\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add the Aardwolf mapper adapter\n\nAdd plugins.aardwolf.mapper. It feeds the core mapper\n(plugins.client.mapper) only through its APIs and events.\n\n- Rooms: GMCP room.info becomes room.add (with the exits) and\n  room.current.set, on the move plugin's room-change event. The first\n  room after a load or a reconnect comes from the GMCP cache or the\n  first room.info.\n- Areas: an unknown area is requested with \"request area\" once per\n  connection, and the room.area reply goes to area.add.\n- Flags: noportal and norecall come from \"Magic walls bounce you back.\"\n  and \"You cannot recall/return home from this room.\", and the room's\n  exits are kept.\n- Requirements: a {\"level\", \"tier\"} requirement is checked against GMCP\n  char.status.level and char.base.tier. Portals and recalls use\n  level + 10 * tier, as the old mapper did.\n- Movement: runs of plain directions become one \"run 3n2e\" speedwalk,\n  a single direction is sent bare, and any other exit is sent as-is.\n- Mismatch: room_mismatch is reported to the client with what changed\n  and the purge command to use.\n\nDocs are in docs/plugins/mapper.md, with an index row, a nav entry and\nthe regenerated table of contents. The new tests are added to the\nmutmut test selection.\n\nAddresses #118\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T23:07:06Z",
          "tree_id": "6a532288d1332d85449034b000a0d8ba43ae47ce",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/6aaa4e2119b508c4cd807eba9ddc6fec900860fb"
        },
        "date": 1795561693666,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5093614.22866538,
            "unit": "iter/sec",
            "range": "stddev: 1.7411887546529826e-8",
            "extra": "mean: 196.3242513287109 nsec\nrounds: 55879"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 247040.12458185497,
            "unit": "iter/sec",
            "range": "stddev: 6.002918784616196e-7",
            "extra": "mean: 4.047925419777941 usec\nrounds: 147995"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5e5753b3b7a67b9464427e68da02ad438a944bd2",
          "message": "feat: import a MUSHclient Aardwolf.db and add the Aardwolf map searches (merges PR #123, addresses #119)\n\n* feat: import a MUSHclient Aardwolf.db and add the Aardwolf map searches\n\nAdd to plugins.aardwolf.mapper:\n\n- importmush <path>: copies a MUSHclient Aardwolf.db into the core map\n  through the plugins.client.mapper APIs.\n  - Path: absolute or starting with ~, and must be a file.\n  - Reading: the database is opened read-only (mode=ro) in a worker\n    thread and checked for the MUSH tables and columns before anything\n    is written. Older schemas without noportal/norecall, exit levels or\n    bookmarks are read too.\n  - Writing: writes run on the event loop in short time slices with\n    progress lines. One import runs at a time, and it stops if the\n    plugin unloads.\n  - Captured data wins and the import only fills gaps, so importing the\n    same file again writes nothing.\n  - Mapping: MUSH info becomes the room details the adapter already\n    stores. noportal and norecall become flags. Exit levels become\n    {\"level\": n} requirements. Portals and recall (* and **) carry over,\n    and bookmarks become notes.\n  - Not imported: nomap rooms, orphan exits, storage, environments.\n- shops, train, quest and notes [here|<area>]: list the rooms whose\n  details hold shop/bank, trainer or questor, or that have a note. They\n  work on imported and captured rooms alike.\n\nThe MUSH reader uses fixed SELECT * queries and reads optional columns\nby name, so no SQL is built from strings. Docs are in\ndocs/plugins/mapper.md. The new tests (a made-up fixture DB built in\ntmp_path) are in the mutmut selection.\n\nAddresses #119\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* test: keep the special-character import path valid on Windows\n\nWindows does not allow ? in a file name, so the path test left the\nWindows CI job failing with WinError 123. The folder name now uses\n#, % and a space on every platform, and adds ? only off Windows.\n\nAddresses #119\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T23:30:09Z",
          "tree_id": "ac4512579d4b4a8fa52bf0d6c6a99546f06cde16",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/5e5753b3b7a67b9464427e68da02ad438a944bd2"
        },
        "date": 1795563049928,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5437603.810485782,
            "unit": "iter/sec",
            "range": "stddev: 9.9699775295395e-8",
            "extra": "mean: 183.90453494820954 nsec\nrounds: 59015"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 295251.92192725826,
            "unit": "iter/sec",
            "range": "stddev: 4.610375519481757e-7",
            "extra": "mean: 3.3869381559737035 usec\nrounds: 152440"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ae1cdbc5bc547eeef8b115ffb1eaaec573658b2c",
          "message": "feat: add Aardwolf custom exits, portals and exit locks to the mapper (merges PR #125, addresses #120)\n\n* feat: add Aardwolf custom exits, portals and exit locks to the mapper\n\nAdd to plugins.aardwolf.mapper:\n\n- Custom exits:\n  - cexit <command> records an exit from the current room. It sends the\n    command and stores the exit when the next room arrives, or times\n    out. With -t, it stores the exit directly without sending anything.\n  - cexits lists them, cexitdel deletes them, and cexitpurge removes\n    them for an area or everywhere (it needs -c).\n  - A command may hold several steps separated by \";\" and wait(N)\n    pauses, as MUSHclient writes them.\n- Exit locks: lockexit shows or sets a {\"level\": n} requirement on any\n  existing exit, plain or custom. Level 0 removes the lock.\n- Portals: portal adds a \"*\" exit to a room with a level. Recall-type\n  commands (recall, home) and -r go under \"**\". portals lists them,\n  portalchange, portallevel and portalrecall edit one by number or\n  command, portaldel deletes one, and portalpurge removes them all.\n- Movement: a step whose command holds \";\" or wait(N) is split. The\n  first chunk goes back to the core, and the rest is sent after the\n  delays. A new move, a stopped or failed walk, disconnect or unload\n  cancels what is still waiting.\n- Bounce portal and bounce recall need no commands. The core path\n  search already chains a recall and a portal from noportal and\n  norecall rooms. Path tests over a test map with the real core\n  pathfinder cover both, plus locks and custom exits.\n\nDocs are in docs/plugins/mapper.md, and tests/test_mapper_paths.py is\nin the mutmut selection.\n\nAddresses #120\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* chore: update the bastproxy core pin in uv.lock\n\nMove the bastproxy pin from 02fd7e92 to 80693576. That adds the batched\nmap write (endavis/bastproxy#761) and the fix that keeps an exit's\nrequirement and cost when its room is recaptured (endavis/bastproxy#763).\nWithout the fix, a lockexit lock or an imported level is lost the next\ntime the character walks through the room. Only the bastproxy entry in\nuv.lock changes.\n\nAddresses #120\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-24T23:55:08Z",
          "tree_id": "b81802f79c048162f1630cfff3ca85928e6f229a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ae1cdbc5bc547eeef8b115ffb1eaaec573658b2c"
        },
        "date": 1795564546249,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3085236.3079401557,
            "unit": "iter/sec",
            "range": "stddev: 4.425691867627412e-8",
            "extra": "mean: 324.1242809915087 nsec\nrounds: 197668"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 159395.28639356434,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017980758726338821",
            "extra": "mean: 6.2737112409390265 usec\nrounds: 175101"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "842f28ba40b348b5daa4cf9dedbf4fef06b1a962",
          "message": "feat: write the MUSHclient import through the core batch API (merges PR #126, addresses #124)\n\nimportmush wrote every area, room, note and exit with its own core\nmapper call, and each call is its own database transaction. On disk\nthat made a large import take many minutes.\n\nThe import now sends areas, rooms with their notes, and exits to\nmap.batch.add in fill mode (overwrite=False), so captured data still\nwins. Chunks stay within the core row cap, counted as core counts them.\nThe import yields to the event loop and checks for an unload between\nchunks, and reports progress after each chunk. The summary line keeps\nits wording, summed from the batch counts: \"flags added to N stored\"\nis rooms - new_rooms and \"updated\" is exits - new_exits.\n\nexit_update and stored_room_with_flags are removed with their tests;\nthe core fill mode does their merge. With approval, five per-item\ntests (unload, write failure, the two yield tests, progress) are\nrewritten to check the same behaviour per batch.\n\nThe lock moves core to cbfa5bd2 for the new_exits count.\n\nAddresses #124\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T00:18:14Z",
          "tree_id": "142153f96354493088b399889428fd9ce062dd5f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/842f28ba40b348b5daa4cf9dedbf4fef06b1a962"
        },
        "date": 1795565933945,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5743145.352247722,
            "unit": "iter/sec",
            "range": "stddev: 3.9057472329187055e-8",
            "extra": "mean: 174.1206148663163 nsec\nrounds: 59330"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 284153.06256827933,
            "unit": "iter/sec",
            "range": "stddev: 5.140313331069639e-7",
            "extra": "mean: 3.519230062001212 usec\nrounds: 145752"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a1779738f303962dbfa9b66673100451c901e436",
          "message": "feat: add web pages for statdb: tables and charts (merges PR #129, addresses #128)\n\nfeat: add web pages for statdb tables and charts\n\nstatdb registers 15 routes under /aardwolf/statdb/ through the core web\nserver: a table page for each listing command (milestones, quests,\nlevels, cps, cpmobs, gqs, gqmobs, mobs, mobkills), a comp page, and four\nstatic SVG charts (quest points and gold per day, time per level, kills\nper area). The core server supplies GET-only routing, the session login\nand the 400 for bad table parameters.\n\nQueries are fixed fragments chosen by column name, with values bound,\nand run in asyncio.to_thread on a read-only connection. The text reports\nare split into a stats part and a summary part so the pages reuse them.\nCharts escape every label and contain no script. The core is moved to\nthe web-server commit in uv.lock.\n\nAddresses #128\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T07:35:25Z",
          "tree_id": "e2021e05be7186dda1c86ed3afa494213034b3b9",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a1779738f303962dbfa9b66673100451c901e436"
        },
        "date": 1795592163949,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5123895.007556592,
            "unit": "iter/sec",
            "range": "stddev: 1.6453548497398315e-8",
            "extra": "mean: 195.16403020070183 nsec\nrounds: 53377"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 269308.6809259545,
            "unit": "iter/sec",
            "range": "stddev: 4.855147072000732e-7",
            "extra": "mean: 3.7132111618598236 usec\nrounds: 143390"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3a6d9f6a16532dd8c182d8cdc20a00975e5604ca",
          "message": "feat: add web pages for the Aardwolf mapper: portals, custom exits and places (merges PR #130, addresses #127)\n\nfeat: add web pages for the Aardwolf mapper\n\nServe the mapper's portals, custom exits (with locked exits) and\nshop, train, quest and note places as sortable, filterable tables\nunder /aardwolf/mapper/, through plugins.core.web:web.route.add.\nEach page builds its rows with the same code as its text command.\nRoom and area cells are link cells to the core mapper pages.\nMove the shared test fakes to tests/mapper_support.py and move\nbastproxy to the core web link-cell release.\n\nAddresses #127\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T07:54:46Z",
          "tree_id": "9fcf4799bbd228c72d6b0c6a65ef7f0d71cab54d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/3a6d9f6a16532dd8c182d8cdc20a00975e5604ca"
        },
        "date": 1795593326465,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3098942.6301878477,
            "unit": "iter/sec",
            "range": "stddev: 3.606040747884322e-8",
            "extra": "mean: 322.6907107794323 nsec\nrounds: 189790"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 174229.95608306368,
            "unit": "iter/sec",
            "range": "stddev: 7.183117884949317e-7",
            "extra": "mean: 5.739541135642901 usec\nrounds: 184366"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ae3b33a7943791ceef063685f58d5d64b66088de",
          "message": "feat: link statdb web cells and return 404 and 400 from the comp page (merges PR #132, addresses #131)\n\nTable pages now return link cells: quests and levels ids link to the\nsingle-row view, cps and gqs ids to their mob lists, and a mob kill's\nroom to the core mapper's room page. Links are added after the query, so\nsorting, filtering and paging on those columns are unchanged.\n\nThe comp page needs both milestone names (400 otherwise) and returns 404\nfor a name that does not exist. It is registered with listed=False, so\nit stays off the core index; the lock moves core to d055c2a5 for that.\n\nAddresses #131\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T08:53:23Z",
          "tree_id": "6283561bae5d1bc52eb85cd4ccf70d163bcf95b3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ae3b33a7943791ceef063685f58d5d64b66088de"
        },
        "date": 1795596841201,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3037271.328743362,
            "unit": "iter/sec",
            "range": "stddev: 8.252079709849145e-8",
            "extra": "mean: 329.24289329585156 nsec\nrounds: 198413"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 158817.5940838293,
            "unit": "iter/sec",
            "range": "stddev: 9.479462668934754e-7",
            "extra": "mean: 6.296531601354988 usec\nrounds: 167477"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a1a8820f1706002327999839ee46d86ebb7784fc",
          "message": "fix: leave NOEXP kills out of XP totals, averages and bonus flags (merges PR #135, addresses #133)\n\nmobk stores a NOEXP kill's would-have XP with noexp=1, but several\nreaders ignored the flag and reported that XP as gained:\n\n- statdb mobs report: XP sums and averages, and the Bonus and Blessing\n  Mobs counts and averages, now count only noexp = 0 kills\n- statdb level report and statmn level message: the kill count and\n  xp/mob average leave NOEXP kills out\n- statmn report: the Mobs XP total leaves NOEXP kills out\n- the text mob list and the web mobs page show no D/E flags on NOEXP rows\n\nKill counts other than those, gold, TP and special kills are unchanged.\nmobk and the schema are unchanged.\n\nAddresses #133\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T09:40:37Z",
          "tree_id": "251c5ebb53595ce029cd4bbab5a23ae0be1902ed",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a1a8820f1706002327999839ee46d86ebb7784fc"
        },
        "date": 1795599673468,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2983964.6261628056,
            "unit": "iter/sec",
            "range": "stddev: 4.176929410428085e-8",
            "extra": "mean: 335.12461616743036 nsec\nrounds: 190840"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170819.61938067593,
            "unit": "iter/sec",
            "range": "stddev: 0.000001404618734036012",
            "extra": "mean: 5.85412848726395 usec\nrounds: 176679"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "05aa7aab93095ff7f5f54e3c43246875c6d0626c",
          "message": "chore: bump virtualenv in the lock to clear the pip-audit finding (merges PR #141, addresses #140)\n\nuv lock --upgrade-package virtualenv moves the transitive dev dependency\nfrom 21.14.12 (PYSEC-2026-4402, fixed in 21.14.13) to 21.15.13.\npyproject.toml is unchanged; doit audit now finds no known\nvulnerabilities.\n\nAddresses #140\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T10:20:57Z",
          "tree_id": "27a6aa9e77a8baa9e7e2376f28bd289623ecc319",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/05aa7aab93095ff7f5f54e3c43246875c6d0626c"
        },
        "date": 1795602099528,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3096730.1591002136,
            "unit": "iter/sec",
            "range": "stddev: 4.2417729334508345e-8",
            "extra": "mean: 322.9212584316872 nsec\nrounds: 186916"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 167915.75505213224,
            "unit": "iter/sec",
            "range": "stddev: 9.06672291508866e-7",
            "extra": "mean: 5.955367319103162 usec\nrounds: 173612"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f91535d4167f003fd25b8d982edbdac36bdca815",
          "message": "feat: make the idle command and glaze regex settings (merges PR #137, addresses #136)\n\nThe idle plugin now has two settings:\n- command (default look): sent when the glaze line fires, read at fire\n  time\n- regex (default ^Your eyes glaze over\\.$): an empty or invalid value is\n  refused by a validator; a change updates the trigger through\n  trigger.update, and a failed update is logged and leaves the trigger\n  on its last working regex\n\nTRIGGER_GLAZE stays a constant (the internal trigger name). The unused\nPLUGIN_ID is removed from the idle libs.\n\nAddresses #136\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T10:26:18Z",
          "tree_id": "7ae96d66b6f901703cfe7dd3f5c72dbb140d0ef9",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f91535d4167f003fd25b8d982edbdac36bdca815"
        },
        "date": 1795602415585,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3104973.3779376415,
            "unit": "iter/sec",
            "range": "stddev: 4.539800066958858e-8",
            "extra": "mean: 322.0639529812044 nsec\nrounds: 191976"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 166092.8876332926,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010669265128325967",
            "extra": "mean: 6.020727402896658 usec\nrounds: 173883"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "303c1bdaef6ebd01ccc9f82e061580292f0adff4",
          "message": "refactor: build each plugin's own event names from its plugin id (merges PR #142, addresses #138)\n\nPlugin libs no longer hold their own plugin id. The own-event constants\nbecome suffixes (SUFFIX_*), and each plugin builds the full name from\nself.plugin_id through the new aardwolf._libs.eventu helpers or the\n\"ev_{plugin_id}_var_<setting>_modified\" decorator template. Other\nplugins' events stay as literals. A new test scans every plugin's libs\nfor its own plugin id.\n\nTests that imported the removed constants build the expected names from\nthe test's plugin id.\n\nAddresses #138\n\nBREAKING CHANGE: the plugin libs packages no longer export PLUGIN_ID,\nPREFIX or their own EVENT_* constants (aflags, config, cp, daily, eq, gq,\niceage, itemid, level, mapper, mobk, move, promptfix, quest, repop,\nscanh, skills, su). The event names themselves are unchanged. Code that\nimported one of these constants should use the plugin id instead: inside\na plugin, aardwolf._libs.eventu.own_event(self.plugin_id, SUFFIX_<X>);\nfor another plugin's event, its full literal name.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T10:56:27Z",
          "tree_id": "695d51cb320e1296cd4b61f988a9448c377b9619",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/303c1bdaef6ebd01ccc9f82e061580292f0adff4"
        },
        "date": 1795604220997,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3060240.825884418,
            "unit": "iter/sec",
            "range": "stddev: 4.145437692061568e-8",
            "extra": "mean: 326.771668275812 nsec\nrounds: 197668"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 168929.92139113366,
            "unit": "iter/sec",
            "range": "stddev: 8.51531481935291e-7",
            "extra": "mean: 5.919614428071861 usec\nrounds: 174826"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "eea92038337218e4cec7bf68523d9576a793fb6b",
          "message": "feat: make user-facing timings, counts, time formats and line lengths settings (merges PR #144, addresses #139)\n\nEach value the issue lists is now a setting in the plugin that uses it,\nwith the old constant as its default and a validator that refuses bad\nvalues. Libs functions take the value as a parameter. A shared validator\nmodule backs the integer and time format checks. The statdb report no\nlonger hard-codes +0000 in its time format.\n\nAddresses #139\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T11:04:19Z",
          "tree_id": "58497a0dbc5f449fcae6c8265cf6917fb28e3b50",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/eea92038337218e4cec7bf68523d9576a793fb6b"
        },
        "date": 1795604706128,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3889725.2162037306,
            "unit": "iter/sec",
            "range": "stddev: 8.629863852893718e-8",
            "extra": "mean: 257.0875690226709 nsec\nrounds: 193163"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 208672.1866809426,
            "unit": "iter/sec",
            "range": "stddev: 7.799431263649532e-7",
            "extra": "mean: 4.792205496600219 usec\nrounds: 108649"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f70bdbe825391945824dad2f273970522ba1b7b5",
          "message": "fix: turn the SCAN tag on so scanh sees the scan output (merges PR #145, addresses #143)\n\nscanh only reads scan lines between {scan} and {/scan}, which Aardwolf\nsends only while the character's SCAN tag is on, and nothing turned it\non. SCAN is set with the MUD's tags command, not option 102.\n\n- a102: new counted tag.toggle API for \"tags <name> on|off\". The first\n  request sends \"on\" and the last release sends \"off\", only while the\n  character is active and only for tags turned on during this\n  connection. Counted tags are sent once when the character becomes\n  active, and the sent set is cleared on disconnect. A reload sends\n  nothing.\n- scanh: requests SCAN at load and releases it on a real unload. The\n  {scan} and {/scan} lines are omitted, so the client does not see raw\n  tags.\n- Docs for a102 and scanh, including the note that tags names differ\n  from option 102 names.\n\nAddresses #143\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T11:17:41Z",
          "tree_id": "164c0dd3f6dc70ceb8065a33ab5534be7b04a44f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f70bdbe825391945824dad2f273970522ba1b7b5"
        },
        "date": 1795605496482,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5316645.9824354695,
            "unit": "iter/sec",
            "range": "stddev: 1.4317174422600537e-8",
            "extra": "mean: 188.08850604378895 nsec\nrounds: 55015"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 271107.1612596253,
            "unit": "iter/sec",
            "range": "stddev: 8.452839920676499e-7",
            "extra": "mean: 3.6885783295202286 usec\nrounds: 145922"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3bd7a09d9fe4ad4bb4b19b5b94aab55321ccd4f6",
          "message": "fix: update the mapper adapter for core mismatch handling and norecall (merges PR #163, addresses #157, #158, #161)\n\n#161: mismatch_lines shows every difference the core mapper reports\n(name, terrain, x/y/z, details, area, exits), escapes the values, and\nfor a held area or exit change suggests #bp.client.mapper.accept <uid>\nand, for changed exits, #bp.client.mapper.ignoreexits <uid>, instead of\npurge -r. purge -a <old> stays for a replaced area. The MUSHclient import\nmaps rooms.ignore_exits_mismatch to the ignoreexits flag.\n\n#158: the norecall regex no longer ends in $, so the message matches with\ntext after the period, as in the old plugin.\n\n#157: no room request is sent after room.area. The room is stored and\ncurrent before its area is requested, and a reply for the same room is\nignored; the reason is recorded in the code and the plugin docs, and a\ntest pins it.\n\nuv.lock: bastproxy bumped to 487c4c4e (includes core #812 and #813, which\nadd accept and ignoreexits).\n\nApproved existing-test edit: test_mismatch_lines_area no longer expects\nthe purge -r hint and expects the accept hint.\n\nAddresses #157\nAddresses #158\nAddresses #161\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T23:05:41Z",
          "tree_id": "b817377bd2630a32dcba00864fa2f482add4c543",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/3bd7a09d9fe4ad4bb4b19b5b94aab55321ccd4f6"
        },
        "date": 1795647977284,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4065656.3560031317,
            "unit": "iter/sec",
            "range": "stddev: 4.2499916331379025e-8",
            "extra": "mean: 245.96274560279875 nsec\nrounds: 191645"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 223167.36326511402,
            "unit": "iter/sec",
            "range": "stddev: 5.938378201687423e-7",
            "extra": "mean: 4.4809419503336585 usec\nrounds: 114247"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a057567263a9ebb122c2f459f43c8bf8ae336d8c",
          "message": "fix: refuse unknown strftime directives in time formats on every platform (merges PR #166, addresses #165)\n\ntime_format_error relied on how the C library treats an unknown\ndirective: glibc returns it unchanged and Windows raises, but macOS drops\nthe % and returns the letter, so %Q was accepted there (the nightly OS\nmatrix failed on test_time_format_refuses[%Q]).\n\nEach % directive is now checked against a fixed portable set (a A b B c\nd H I j m M p S U w W x X y Y Z z); %% is a literal percent but a format\nstill needs one real directive. Flags (%-d, %#d) and the E/O modifiers\nare platform-specific and refused. An unknown directive is named in the\nmessage (\"unsupported strftime directive: %Q\"). time.strftime still runs\nlast for errors it raises. Every settings default (daily, afk, statdb) is\naccepted, and a test mimics the BSD behaviour so Linux CI covers it.\n\nThe timeformat rows in the daily, statdb and afk docs list the accepted\ndirectives.\n\nAddresses #165\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T23:18:57Z",
          "tree_id": "abc0e5f07ba9f9c73e737a3a19fe132bdd98208c",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a057567263a9ebb122c2f459f43c8bf8ae336d8c"
        },
        "date": 1795648770585,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3596756.502517256,
            "unit": "iter/sec",
            "range": "stddev: 4.422646078146392e-8",
            "extra": "mean: 278.0282733346368 nsec\nrounds: 196890"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 186736.62221407937,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013989860953451133",
            "extra": "mean: 5.355135956425173 usec\nrounds: 105486"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2c3b5515dcde98c8bc1a0d0460f6ffbd71092437",
          "message": "fix: stop the statmn out-of-order and quest_status undeclared-key warnings (merges PR #167, addresses #162, #164)\n\n#162: the level plugin raises level_gain from its empty-line callback,\nand statmn's _queue registered _flush on that same empty-line event while\nit was running, so the core ran it in the same pass and logged \"called\nout of order\". _queue now checks plugins.core.events:event.stack.get and,\nwhen the empty-line event is being raised and nothing is waiting yet,\nflushes at once instead of registering. The message still shows at that\nempty line. Messages queued outside an empty line (quest, cp, gq) still\nwait for the next one and go out together.\n\n#164: quest_status passes the GMCP status data through, which can carry\nwait; wait is now described in its arg_descriptions, like quest_comp\n(#50).\n\nDocs: statmn (completion messages, events) and quest (quest_status row).\n\nAddresses #162\nAddresses #164\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T23:25:35Z",
          "tree_id": "504e1b0d916c5bbca913b7a77d96d9f7621ff7cd",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2c3b5515dcde98c8bc1a0d0460f6ffbd71092437"
        },
        "date": 1795649176258,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4988258.159284093,
            "unit": "iter/sec",
            "range": "stddev: 1.498805048967424e-8",
            "extra": "mean: 200.47077919149203 nsec\nrounds: 52362"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270438.3732654753,
            "unit": "iter/sec",
            "range": "stddev: 5.111743139046358e-7",
            "extra": "mean: 3.6977001004896297 usec\nrounds: 143308"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e7b57549698509f040e4fc988c433806169defc8",
          "message": "fix: correct campaign and gq tracking for repeated mobs, ended campaigns and wins (merges PR #168, addresses #154, #155, #153)\n\n#154: a mobk_kill carries only the mob's name. cp and gq keep removing\nthe first match (the same in both plugins), and when the killed name is\nlisted at more than one location they now queue `campaign check` or\n`gq check` after raising the mobs-left event, so the MUD's list replaces\nthe guess at once. Duplicates at one location queue nothing.\n\n#155: scanh asks plugins.aardwolf.cp:oncp at every {scan} start and clears\nits campaign targets unless cp is loaded and a campaign is on; at load it\nreads the mobs left only while oncp is true. This covers a campaign that\nexpires without a completion or failure event, a stale state after a\nrestart, and cp being unloaded. No new cp API or event.\n\n#153: the gq win announcement trigger is always on (no longer in gqin) and\nfollows the old regex forms. When the winner is the character (case\nignored), gq_won is raised even if the join was missed or the gq number\ndiffers (logged at debug), with won set and finishtime filled in so statdb\ncounts the win.\n\nDocs: cp, gq and scanh plugin pages.\n\nApproved existing-test edits (#153): ALWAYS_ON gains gq_wonannounce in\ntest_gq_libs.py and test_gq_plugin.py; the always-on count test now\nexpects eight and is renamed; the gqin group no longer holds\ngq_wonannounce; the \"1st win!\" case now matches and moved to its own\nannouncement test; test_announce_of_another_gquest_does_nothing became\ntest_announce_of_another_gquest_number_still_raises_won.\n\nAddresses #154\nAddresses #155\nAddresses #153\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-25T23:42:16Z",
          "tree_id": "0cffb06feeebc7ed8f9ed760b4194cea506d603d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e7b57549698509f040e4fc988c433806169defc8"
        },
        "date": 1795650170949,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5930554.574444823,
            "unit": "iter/sec",
            "range": "stddev: 1.661510327297858e-8",
            "extra": "mean: 168.61829487398538 nsec\nrounds: 60887"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 291242.80902809015,
            "unit": "iter/sec",
            "range": "stddev: 5.703139365689742e-7",
            "extra": "mean: 3.433561169585995 usec\nrounds: 152208"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c06fada82f131e7d3b905654c0b8d4964d12cb02",
          "message": "fix: eq bags, death, container refresh, optional items, and itemkeep forgetting (#146, #147, #148, #149, #152) (merges PR #169, addresses #146, #147, #148, #149, #152)\n\n* fix: give bags worn, on the keyring or in the vault their own container\n\nEqState.commit only made a container for a bag seen in the inventory or\nin another bag, so a worn bag, a keyring bag or a vault bag had no\ncontainer and no read, and inv <serial> said it did not exist. A bag\n(item type 11) now gets a container and a read the first time it is seen\nin any block. It still goes when it leaves the inventory.\n\nDocs: eq plugin page (Bags, and the new-bag note).\n\nAddresses #146\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: forget what is carried when the character dies and read it again\n\nAardwolf leaves the worn and carried items in the corpse. eq now has its\nown ^You die\\.$ trigger (eq_dead; the line is still shown).\nEqState.reset_carried forgets Worn, Inventory, Keyring, the bags and\ntheir items, and keeps the vault, its counts, whether it was read and\nthe bags in it. The plugin then drops a block being read, removes the\ntypes of the dropped bags and queues the same reads as refresh.\n\nApproved existing-test edit: test_after_load's trigger set gains eq_dead.\n\nDocs: eq plugin page (Death, MUD output, old-plugin table, changes).\n\nAddresses #147\nGrouped under #146: one PR for #146, #147, #148, #149 and #152, as asked.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add the container.refresh API to read one container\n\nplugins.aardwolf.eq:container.refresh(cid) queues the read of Worn,\nInventory, Keyring, Vault (names not case sensitive) or a bag serial,\nint or text, and returns True when it was queued. It returns False for\nan unknown container, or for the vault outside a bank. _queue now\nreturns whether it queued. This is the port of the old\neq.getcontainer refresh().\n\nDocs: eq plugin page (API table, old-plugin table).\n\nAddresses #148\nGrouped under #146: one PR for #146, #147, #148, #149 and #152, as asked.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: let icache, get and put run without an item\n\nThe item argument of icache, get and put is now optional. A bare get or\nput sends exactly get or put, with no trailing space, and a bare icache\nsays how many items are in the cache.\n\nDocs: eq plugin page (command table).\n\nAddresses #149\nGrouped under #146: one PR for #146, #147, #148, #149 and #152, as asked.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: forget a kept item once it leaves the inventory\n\nitemkeep remembered every serial it kept, so an item that left (given,\nsold, left in a corpse) and came back without its K was not kept again.\nIt now listens to eq_inventory_removed and forgets that serial, so the\nitem is kept again when it returns.\n\nDocs: itemkeep plugin page.\n\nAddresses #152\nGrouped under #146: one PR for #146, #147, #148, #149 and #152, as asked.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T07:42:33Z",
          "tree_id": "1440cba64d08852c360af68ef746687791e3277e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/c06fada82f131e7d3b905654c0b8d4964d12cb02"
        },
        "date": 1795678987393,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5797429.370101309,
            "unit": "iter/sec",
            "range": "stddev: 1.1988861189968774e-8",
            "extra": "mean: 172.49024285784876 nsec\nrounds: 59542"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 289126.2531507253,
            "unit": "iter/sec",
            "range": "stddev: 4.168366487753935e-7",
            "extra": "mean: 3.4586966389340192 usec\nrounds: 149032"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "440027f573e9b134ca8016eae102828298280032",
          "message": "fix: eqdb itype as a number for old rows, and WAL mode for statdb and eqdb (#150, #151) (merges PR #170, addresses #150, #151)\n\n* fix: store eqdb itype as the object type number for old rows too\n\nThe old proxy stored items.itype as the type name the MUD sent\n(Weapon); the new parser stores the OBJECTTYPES number, so item.get\nreturned text for old rows and an int for new ones. eqdb's schema goes\nto version 2: its migration maps every text itype through\nOBJECTTYPESREV (stripped, case ignored) and leaves unknown names and\nnumbers as they are. The core backs the version 1 file up first.\n\nDocs: eqdb (version 2, itype, the old proxy should not use the upgraded\nfile, and the \"Bugs fixed\" note on type details corrected: only spells\nrows were never saved) and eq (unique is now a bool).\n\nApproved existing-test edit: test_tables_are_the_old_ones and\ntest_database_is_created expect version 2.\n\nAddresses #150\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: open the statdb and eqdb databases in WAL mode\n\nThe old plugins set journal_mode=WAL; the new ones set no journal mode,\nso statdb's web pages, which read while the proxy writes, and the\nwriter block each other. Both plugins now pass journal_mode=\"wal\" to\nplugins.core.sqldb:database.add (endavis/bastproxy#829), and uv.lock\nmoves to core d3e4d509, which adds that option.\n\nDocs: eqdb (the pragma row split in two: foreign keys stay off, WAL is\npassed to database.add; the -wal and -shm files) and statdb.\n\nAddresses #151\nGrouped under #150: one PR for #150 and #151, as asked.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T09:25:56Z",
          "tree_id": "82612e805df71f396b4dd2c6629ef989c8c0a3f5",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/440027f573e9b134ca8016eae102828298280032"
        },
        "date": 1795685193837,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5731054.272721199,
            "unit": "iter/sec",
            "range": "stddev: 1.631285528345609e-8",
            "extra": "mean: 174.4879654621005 nsec\nrounds: 58942"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 291576.1138108209,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011084048518610191",
            "extra": "mean: 3.4296362172136488 usec\nrounds: 149926"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d340a4966aeded9d15311f8f20641ccd944887fc",
          "message": "docs: record small behaviour changes found in the migration audit (merges PR #171, addresses #159)\n\nEach plugin page's changes from the old plugin now records the eight\nchanges the audit found, all kept as intended (the user chose to file\nno fix issue):\n\n- su: add all uses skill.is.practiced (more than 10 percent), not 1.\n- statdb: an existing milestone is skipped without a client message.\n- afk: a queued tell keeps only timestamp, player and msg.\n- connect: no empty line after look and map at first active.\n- mobk and the aardu docstring: a damage line ends in ! or ., no\n  longer | (a literal in the old character class).\n- whois: a stat with an empty label is skipped.\n- a102: a client toggle is used only with flag 1 or 2 and a known\n  option; the old bool() read OFF as on and unknown options raised.\n- itemid: the identify command type regex is ^identify \\d+$.\n\nThe issue said the old itemid regex was .*; it was\n^identify (?P<item>.*)$.\n\nAddresses #159\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T18:42:09Z",
          "tree_id": "c4c0a24183a7242d03a84e722adfce5c428df484",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/d340a4966aeded9d15311f8f20641ccd944887fc"
        },
        "date": 1795718572685,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4888848.5102010425,
            "unit": "iter/sec",
            "range": "stddev: 1.7330627388653966e-8",
            "extra": "mean: 204.54714395698824 nsec\nrounds: 50654"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 264723.018569941,
            "unit": "iter/sec",
            "range": "stddev: 5.435055965883612e-7",
            "extra": "mean: 3.7775332322897173 usec\nrounds: 142512"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "eec928fa516ecb7188de314ad1d178065470d8f1",
          "message": "feat: add a hunger plugin that drinks when hungry or thirsty (merges PR #176, addresses #174)\n\nplugins.aardwolf.hunger drinks from a configured container when any of\nAardwolf's six hunger or thirst stage lines arrives (start to feel,\nvery, starving/dehydrated). Drinking is off by default; a cooldown\n(default 60 s) stops the repeating lines from sending a burst. Orange\njuice satisfies both, so there is no eating (the user's decision).\n\nThe container is fetched through plugins.aardwolf.eq:item.fetch, the\ndrink goes out once eq reports eq_taken, and item.put returns it.\nReply triggers (drank, \"<container> is empty.\", filled, no liquid\nsource) are on only while a drink or fill the plugin sent is waiting.\nA missing or empty container gives one client message and stops\ndrinking until the setting changes or the container is filled.\n\nfillsource records the current GMCP room, and optionally a source\nobject. fill fills in that room, or walks there with\nplugins.client.mapper:walk.start and fills once on walk_done; failed,\nstopped or impossible walks are reported. Only the fill command starts\na walk. An automatic fill runs only when the character enters the fill\nroom with the container known to be empty.\n\nThe Aardwolf lines come from the user's live check on 2026-11-26.\ndrink/fill with a serial are still to be confirmed live.\n\nDocs: docs/plugins/hunger.md, the plugin index and the nav.\n\nAddresses #174\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T20:29:13Z",
          "tree_id": "f2f0a0cd4c326c9b60924d2929c7dba6022fdb8e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/eec928fa516ecb7188de314ad1d178065470d8f1"
        },
        "date": 1795724996894,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5163845.177254341,
            "unit": "iter/sec",
            "range": "stddev: 1.4297177092719347e-8",
            "extra": "mean: 193.65414060142453 nsec\nrounds: 53328"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270906.91742496646,
            "unit": "iter/sec",
            "range": "stddev: 4.6940669016844794e-7",
            "extra": "mean: 3.6913047828576455 usec\nrounds: 143576"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "77bff8753c8a7b1d9198006813a077c13c56b6e3",
          "message": "feat: add a mapper portal by item serial, recorded by entering it (merges PR #181, addresses #175)\n\n* feat: add a mapper portal by item serial, recorded by entering it\n\n`portal <serial>` looks the item up through eq, takes it out of its\ncontainer, holds it in the portal slot, sends `enter`, and stores the\nnext room as a `*` exit with the item's level. The portal and the\nslot's previous item are then restored. The exit is stored as a\nportal-by-serial marker; a walk expands it into the same steps, and the\nrequirement callback blocks it when eq no longer has the item. Text\nportals are unchanged.\n\nThe portal wear slot, whether `enter` alone takes the portal, and the\nrefusal lines other than noportal are still to be confirmed live.\n\nAddresses #175\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: wear a portal where Aardwolf puts it, in the slot or held\n\nThe portal wear location is bought: a character with it wears a portal\nthere, and one without it holds the portal. A plain wear puts it in the\nright place and swaps out what was there. Using a portal by serial now\nsends a plain wear, notes the items in the portal and held slots\nbeforehand, and after the room change puts the portal back and\nre-equips the item from the slot the portal landed in. When eq has not\nseen where it went, the slot whose item changed is restored; when\nnothing can be decided, the portal is put back and a warning is logged.\n\nThe portal-by-serial tests now expect the plain wear with no unequip\nfirst, as approved by the user. FakeEq gains a lands option.\n\nAddresses #175\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T22:05:26Z",
          "tree_id": "18b948cccf90102e90a311f6e047df5cdee417c0",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/77bff8753c8a7b1d9198006813a077c13c56b6e3"
        },
        "date": 1795730770265,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3074179.9367280905,
            "unit": "iter/sec",
            "range": "stddev: 4.8488736285345554e-8",
            "extra": "mean: 325.2900027264895 nsec\nrounds: 198099"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170196.34060619186,
            "unit": "iter/sec",
            "range": "stddev: 8.409600547591711e-7",
            "extra": "mean: 5.875566985977954 usec\nrounds: 176119"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "463136b63d4ca35d8435405781de3d73dc908cea",
          "message": "fix: mark a battle prompt whose value holds spaces as a prompt (merges PR #182, addresses #178)\n\nA prompt value ended at the first character of the fixed text after it.\nIn the battle prompt the enemy health value is followed by \" ]>\", so the\nvalue stopped at its first space and could not hold \"Enemy: 100%\". The\nbattle line never matched, was not marked is_prompt, and got no GA, so\nhide windows stayed open in combat.\n\nWhen the fixed text after a value starts with blanks and has other text,\nthe value now ends at that text's first non-blank character and the\nblanks match as \\s*. Values stay possessive, so matching stays linear.\n\nAddresses #178\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T22:25:50Z",
          "tree_id": "7066ceecb8691a07e9a6df875e7b2f48b06483b5",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/463136b63d4ca35d8435405781de3d73dc908cea"
        },
        "date": 1795731991274,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6058727.983566201,
            "unit": "iter/sec",
            "range": "stddev: 1.1252199929520109e-8",
            "extra": "mean: 165.05114649682528 nsec\nrounds: 62329"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 311038.5110763722,
            "unit": "iter/sec",
            "range": "stddev: 3.450615147769743e-7",
            "extra": "mean: 3.2150359662519756 usec\nrounds: 156202"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "734e25c49716e6b7cdfa103006e77c68f92cf1c8",
          "message": "feat: gulp instead of drink in the hunger plugin (merges PR #183, addresses #180)\n\nAn automatic drink now sends gulp <serial>. Aardwolf's gulp drinks until\nthe container is empty, the character is drunk, thirst is quenched or\nthe character is full, so one hunger or thirst line usually leaves the\ncharacter full instead of needing several drinks.\n\nA gulp answers with one line, \"You gulp down <liquid> from <container>.\",\nfollowed by \"You are now full.\". The drank trigger now matches it as\nwell as the drink line, so the reply wait ends on it. The empty-container\nhandling is unchanged.\n\nThe 11 existing plugin test expectations of \"drink <serial>\" now expect\n\"gulp <serial>\", as approved by the user.\n\nAddresses #180\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T22:44:51Z",
          "tree_id": "6182a8dfecd061926602e6024871e3ebde83d35e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/734e25c49716e6b7cdfa103006e77c68f92cf1c8"
        },
        "date": 1795733127377,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3825476.189336654,
            "unit": "iter/sec",
            "range": "stddev: 3.97234544945326e-8",
            "extra": "mean: 261.40536511178817 nsec\nrounds: 196967"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 220429.81466553692,
            "unit": "iter/sec",
            "range": "stddev: 8.547507644882516e-7",
            "extra": "mean: 4.536591393125845 usec\nrounds: 115036"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2f0de9e3857ec2afc7377ee96356110f0ecdb0ec",
          "message": "fix: refuse to record a portal above the character's level (merges PR #185, addresses #184)\n\n_command_portal now checks the portal's level (eq's item level or -l)\nwith the same tier-adjusted requirement check walks use, and refuses\nat once with \"Mapper: <name> (<serial>) needs level <N>\". Nothing is\nsent to the MUD and nothing is stored.\n\nAddresses #184\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T23:13:03Z",
          "tree_id": "ac19bce1735ca168b88927b55d3e4d5b0e4bec82",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2f0de9e3857ec2afc7377ee96356110f0ecdb0ec"
        },
        "date": 1795734814353,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5820126.793534802,
            "unit": "iter/sec",
            "range": "stddev: 1.706231552511842e-8",
            "extra": "mean: 171.81756265358936 nsec\nrounds: 59015"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 282852.48659575096,
            "unit": "iter/sec",
            "range": "stddev: 0.0000029090856476647103",
            "extra": "mean: 3.535411733640464 usec\nrounds: 155280"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "493820119e3b4dd2b5b385bc5dbe39f7ac667a9b",
          "message": "fix: hide the spellup tag lines the skills plugin reads from the client (merges PR #187, addresses #179)\n\nSet omit on the six skills tag triggers (affon, affoff, recon, recoff,\nskillgain, sfail) so the client no longer sees raw tag lines. The plugin\nand su events still fire. Update the skills plugin docs, and flip the two\nexisting assertions that expected the lines to be shown.\n\nAddresses #179\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T23:29:59Z",
          "tree_id": "438fa32d41c5542c65c178f6b29bc9526b5906ff",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/493820119e3b4dd2b5b385bc5dbe39f7ac667a9b"
        },
        "date": 1795735831625,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3049050.576567949,
            "unit": "iter/sec",
            "range": "stddev: 3.895751095135151e-8",
            "extra": "mean: 327.97094534444 nsec\nrounds: 198531"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 177059.46531209996,
            "unit": "iter/sec",
            "range": "stddev: 6.005644544172695e-7",
            "extra": "mean: 5.647820059985585 usec\nrounds: 186012"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "15c4d77c5aac0244e3fef7ed05df7d3bf407d98f",
          "message": "fix: treat an already-full container as a finished fill in the hunger plugin (merges PR #188, addresses #186)\n\nAdd a reply trigger for \"<container> is already full.\" that ends the\nawaited fill reply and clears the empty mark and block, as \"You fill ...\"\ndoes. Previously the plugin waited out PENDING_TIMEOUT and left the empty\nmark set.\n\nAddresses #186\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-26T23:35:31Z",
          "tree_id": "ca6576cb4df0923aa82dda3eab971a0bc36ac4e1",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/15c4d77c5aac0244e3fef7ed05df7d3bf407d98f"
        },
        "date": 1795736162593,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2992298.742307587,
            "unit": "iter/sec",
            "range": "stddev: 4.6326117298584436e-8",
            "extra": "mean: 334.1912309293104 nsec\nrounds: 192345"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170063.8396941017,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010164183155975552",
            "extra": "mean: 5.8801447844452195 usec\nrounds: 177305"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fad5f14ed80db1b9c2dc8546915b68a3353b14bf",
          "message": "feat: add the Aardwolf mapper commands under #bp.client.mapper (merges PR #190, addresses #189)\n\nOn load, the Aardwolf mapper adds each of its own user commands under\nplugins.client.mapper with plugins.core.commands:command.add.for.plugin\n(endavis/bastproxy#839, ADR-0024). They work as\n#bp.client.mapper.<name> and are listed in an aardwolf.mapper section.\nThe old #bp.aardwolf.mapper.<name> names keep working and are documented\nas deprecated.\n\nThe commands are the class's own _command_* methods, so the base\nhelp/save/reset/set are left out and a new command is picked up without\na list to update. A test checks the names never clash with the core\nmapper's commands.\n\nuv.lock moves bastproxy from d3e4d509 to b2b81bf6, the first core commit\nwith the API.\n\nAddresses #189\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T00:12:26Z",
          "tree_id": "cde0673a5c7faa95824030c72a653671b4b2bf94",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/fad5f14ed80db1b9c2dc8546915b68a3353b14bf"
        },
        "date": 1795738382038,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3767136.1176111796,
            "unit": "iter/sec",
            "range": "stddev: 3.802464046423064e-8",
            "extra": "mean: 265.45364138159175 nsec\nrounds: 197123"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 203643.0129237905,
            "unit": "iter/sec",
            "range": "stddev: 8.791408378844165e-7",
            "extra": "mean: 4.910553942620319 usec\nrounds: 108050"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5c15d3ad1da8d1bae575efb9120535859b66e0a0",
          "message": "refactor: print the mapper tables through the core table.format (merges PR #192, addresses #191)\n\nshops, train, quest, notes, cexits, the lockexit exit list and portals\nnow print through plugins.core.utils:table.format, like the core\nmapper's find. Columns line up, colour codes no longer throw them off,\nand long cells wrap to the line length. Before, the cells were joined\nwith \" | \".\n\nThe libs gain the column lists and table_data, which turns the row\ntuples the plugin already builds (and the web pages share) into dicts.\ntable_lines and search_lines are removed. plugins.core.utils is now\nin PLUGIN_DEPENDENCIES.\n\nThe test fake records each table.format call, so the tests check the\ncells the plugin passes in. Assertions that only checked the old \" | \"\nlines were rewritten to check the same cells, with the user's approval.\n\nPart 1 of 5 under #191; statmn, mobk, cp and statdb follow.\n\nAddresses #191\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T01:03:40Z",
          "tree_id": "1e9d781a38047c894cf427f3e38bbe087a58ae6f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/5c15d3ad1da8d1bae575efb9120535859b66e0a0"
        },
        "date": 1795741459380,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3133417.783429858,
            "unit": "iter/sec",
            "range": "stddev: 4.272769666323454e-8",
            "extra": "mean: 319.1403346493406 nsec\nrounds: 189072"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 173940.2736980696,
            "unit": "iter/sec",
            "range": "stddev: 8.677097182380342e-7",
            "extra": "mean: 5.749099841798731 usec\nrounds: 179534"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6a812def3d006276a5e9995cd94903137554132e",
          "message": "refactor: print the mobk damage table through the core table.format (merges PR #193, addresses #191)\n\nThe last command built its damage-type table by hand with fixed widths and\na dashed rule. It now passes the rows to plugins.core.utils:table.format,\nso the columns line up whatever the damage-type names. The libs hold the\ncolumn list and a pure rows-to-dicts helper. The numeric columns are now\nleft-justified, as table.format does for every column.\n\nPart 3 of 5 under #191. Addresses #191.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T01:21:21Z",
          "tree_id": "c4a1e1f4bcbf5f0dcf397cbbcf2373dacfed80a2",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/6a812def3d006276a5e9995cd94903137554132e"
        },
        "date": 1795742515146,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2854226.254095564,
            "unit": "iter/sec",
            "range": "stddev: 1.3121272630628419e-7",
            "extra": "mean: 350.35764896531515 nsec\nrounds: 195734"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 167484.09440833496,
            "unit": "iter/sec",
            "range": "stddev: 0.00000768183605438982",
            "extra": "mean: 5.970716225517797 usec\nrounds: 175717"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "97bba6986a57c393f22de204bb4fbcd4ad15e418",
          "message": "refactor: print the statmn totals table through the core table.format API (merges PR #194, addresses #191)\n\nThe per-type totals table of the statmn report was laid out by hand with a\nfixed format string and two dividers. It now goes through\nplugins.core.utils:table.format, passed into the libs through Formatters.\nThe libs hold the column list and a pure stat_data helper; colour stays in\nthe cells. The centre title line keeps the linelength setting; the table\nitself takes the proxy's line length and left-aligns its cells.\n\nTests rewritten because they only checked the old layout: the report layout\nand line-length tests in test_statmn_libs.py, and the line-length and timer\nreport tests in test_statmn_plugin.py. The cells, order and counts they\nassert are unchanged.\n\nPart 2 of 5 under #191. Addresses #191\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T01:27:01Z",
          "tree_id": "d14e43f0d8767f3c30c31938725b57ad76fb9c0b",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/97bba6986a57c393f22de204bb4fbcd4ad15e418"
        },
        "date": 1795742855049,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3110209.416250026,
            "unit": "iter/sec",
            "range": "stddev: 4.680628289383276e-8",
            "extra": "mean: 321.5217582376489 nsec\nrounds: 190877"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 152034.1196067736,
            "unit": "iter/sec",
            "range": "stddev: 0.000002712762247554549",
            "extra": "mean: 6.577470916307703 usec\nrounds: 175717"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "94ac3f7c3bdace3794fa6e686345d89e45667f9f",
          "message": "refactor: print the cp mobs-left list through table.format (merges PR #195, addresses #191)\n\nThe cp show command built its table by hand. Print it through the core\nplugins.core.utils:table.format API. The libs hold the column list and a\npure rows-to-dicts helper; the dead-mob colour stays in the cell text,\non both cells so the whole row stays red.\n\nAddresses #191. Part 4 of 5 under #191.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T01:33:49Z",
          "tree_id": "8f8a8a190e7de70bd6edaab354e7435a269bc1f0",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/94ac3f7c3bdace3794fa6e686345d89e45667f9f"
        },
        "date": 1795743264988,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3955496.0853482173,
            "unit": "iter/sec",
            "range": "stddev: 3.6897528120542674e-8",
            "extra": "mean: 252.81278970396608 nsec\nrounds: 194667"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 217898.37278031433,
            "unit": "iter/sec",
            "range": "stddev: 5.874138884922965e-7",
            "extra": "mean: 4.589295400604953 usec\nrounds: 113341"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8e183a5a6d859398f91eda6a2871819f94f4ac4a",
          "message": "refactor: print the statdb tables through the core table.format (merges PR #196, addresses #191)\n\n* refactor: print the statdb tables through the core table.format (part 5 of 5)\n\nThe milestone list, the milestone comparison, the quest lists, the level\nlist and the mob kill list now build rows and columns in the libs and\nprint through plugins.core.utils:table.format, which the plugin injects\nthrough Formatters.table. The libs stay free of bastproxy imports. The\nweb milestone read stays in the worker thread; formatting moves to the\nloop.\n\nCells are now left-aligned, headers use the core colour and each table\nhas a title line. Assertions that only checked the old hand-built layout\nnow check the rows and columns passed to table.format.\n\nAddresses #191\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* refactor: print the statdb cp, gq and mob report tables through table.format\n\nThe cps, gqs and mobs lists and the mob lists of show_cp and show_gq\nnow build rows and columns in the libs and print through the injected\nFormatters.table, like the other statdb tables. Colour stays in the cell\ntext; a no-exp kill colours each of its four xp cells. Assertions that\nonly checked the old hand-built layout now check the rows and columns\npassed to table.format.\n\nAddresses #191\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T01:41:44Z",
          "tree_id": "e9e766c2468056f9e3faa765f9f7af2c51f81dc9",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/8e183a5a6d859398f91eda6a2871819f94f4ac4a"
        },
        "date": 1795743735903,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5673292.2860370455,
            "unit": "iter/sec",
            "range": "stddev: 1.401978476428935e-8",
            "extra": "mean: 176.26449503777079 nsec\nrounds: 58945"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 288090.0395644516,
            "unit": "iter/sec",
            "range": "stddev: 3.32309941307108e-7",
            "extra": "mean: 3.471137015052128 usec\nrounds: 147929"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "739cbb1bac669c650f823fdb77cd4475b207a5f8",
          "message": "docs: describe eq on a PK death and record the live-checked death timing (merges PR #197, addresses #177)\n\nThe Death bullet in the eq docs now gives the read order a live check of a\ndeath to a mob showed: the {invmon} action 1 and action 3 stream, then the\nempty eqdata, invdata and keyring data replies, none reaching the client.\nIt replaces the \"inferred, not checked live\" wording there and in the\n\"Changed: death\" entry.\n\nIt also covers a PK death, which keeps the equipment: eq still forgets and\nre-reads, so its APIs report an empty character until the re-reads are\nanswered.\n\nAddresses #177\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T09:15:41Z",
          "tree_id": "58cf41992176b799dfc5456ae509930dddf86d3c",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/739cbb1bac669c650f823fdb77cd4475b207a5f8"
        },
        "date": 1795770974984,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2946664.8369271923,
            "unit": "iter/sec",
            "range": "stddev: 9.304653535105101e-8",
            "extra": "mean: 339.36672656765694 nsec\nrounds: 194629"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 171765.75497609412,
            "unit": "iter/sec",
            "range": "stddev: 8.861720938204811e-7",
            "extra": "mean: 5.821882249690441 usec\nrounds: 174887"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5d85cf62c1a492c5c3514328188bb8e1b691f8a8",
          "message": "fix: head the statdb comparison columns in time order (merges PR #199, addresses #198)\n\nformat_comparison built the column headers from the two milestone names\nbefore swapping the rows into time order, so comp 5 3 headed its columns\n5 and 3 while showing milestone 3's values first. The columns are now\nbuilt after the swap, so each header names the milestone whose values\nsit under it. The web comp page shares this path.\n\ntest_compare_one_and_two_names_in_either_order asserted the mislabelled\nheader for comp 5 3; it now expects 3 then 5, as the issue states. A new\ntest checks the headers against the data for both name orders.\n\nAddresses #198\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T09:30:03Z",
          "tree_id": "2ff70b135a582fe8bbe32142466c7f78af661dc8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/5d85cf62c1a492c5c3514328188bb8e1b691f8a8"
        },
        "date": 1795771848386,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3659456.80076167,
            "unit": "iter/sec",
            "range": "stddev: 3.7810206047126635e-8",
            "extra": "mean: 273.2646003067621 nsec\nrounds: 199921"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 198619.58729615866,
            "unit": "iter/sec",
            "range": "stddev: 6.420350031719799e-7",
            "extra": "mean: 5.03475016544524 usec\nrounds: 105776"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "6d3a04ca20a2dce9b56bab9b714fad197fe14c7c",
          "message": "docs: correct the itemid notes that say the old itype was a number (merges PR #200, addresses #172)\n\nTwo \"Changes from the old plugin\" entries said the old itype was an int,\nso format crashed and the Light and Portal checks never matched. In the\nold code path itype was the name from the {invheader} line, so those\nworked. The two entries become one \"Changed\" entry that says what did\nchange: parse_item_data maps the name to its OBJECTTYPES number, and\nformat takes the shown name from the table and compares the number with\nOBJECTTYPESREV.\n\nAddresses #172\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T09:43:47Z",
          "tree_id": "2697a44aa2e1a1c9bc072423865fdf3a782c7fe6",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/6d3a04ca20a2dce9b56bab9b714fad197fe14c7c"
        },
        "date": 1795772659197,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3043825.1195261716,
            "unit": "iter/sec",
            "range": "stddev: 5.136067260232688e-8",
            "extra": "mean: 328.5339862612306 nsec\nrounds: 195351"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 168705.46500789083,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011350282252698244",
            "extra": "mean: 5.9274902561883644 usec\nrounds: 174521"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f979822e750fc4756a570dd809ff2aa16781454f",
          "message": "fix: pad the statdb milestone rows so every row has every column (merges PR #202, addresses #201)\n\nfix: pad the last statdb milestone row so every column key is present\n\nmilestone_data grouped the names three to a row with zip(strict=False),\nso a last row could lack the \"third\" key and core table.format raised\nKeyError, failing the web page and the list command. Pad every row with\n\"\" for the missing cells.\n\nTableRecorder in the test support now raises when a recorded row lacks\na column key, mirroring table.format, so every statdb table is checked.\nThe other row builders (comparison, quests, levels, campaigns, global\nquests, mobs) build fixed-key rows and needed no change.\n\nAddresses #201\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T13:47:31Z",
          "tree_id": "ed6915640b25bd408720ed805840d1a934c9c874",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f979822e750fc4756a570dd809ff2aa16781454f"
        },
        "date": 1795787292528,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2811815.679683963,
            "unit": "iter/sec",
            "range": "stddev: 4.829585746567559e-8",
            "extra": "mean: 355.6420882155391 nsec\nrounds: 188006"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 172114.79832157592,
            "unit": "iter/sec",
            "range": "stddev: 9.14936234762223e-7",
            "extra": "mean: 5.810075657362242 usec\nrounds: 178859"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7081d89a148d7232fa7637ab2d27869bb9c2b450",
          "message": "fix: store mapper room coordinates only for continent rooms (merges PR #204, addresses #203)\n\nfix: store room x and y only for continent rooms\n\nRooms outside a continent (coord.cont 0) share one x/y pair for the\nwhole area, so storing it put unrelated rooms on the same map spot.\nroom_from_gmcp now sets x and y from the GMCP coord only when cont is 1\nand leaves them unset (None) otherwise. coord_id and cont stay in details.\nThe core room_differences skips a None update, so such a room is not\nreported as a mismatch on every visit.\n\nThe MUSHclient import is unchanged: the old map db has no cont column.\n\nAddresses #203\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T15:21:24Z",
          "tree_id": "6a3eadd78d03cb444d41cc90c27f7fed9ea5bd66",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/7081d89a148d7232fa7637ab2d27869bb9c2b450"
        },
        "date": 1795792923672,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3094350.4173344844,
            "unit": "iter/sec",
            "range": "stddev: 4.617181862507515e-8",
            "extra": "mean: 323.1696043208363 nsec\nrounds: 187618"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 165753.121243169,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013827779104342787",
            "extra": "mean: 6.0330688948713345 usec\nrounds: 175717"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "62fc0476ffe49078bfb92c338048b7607e750eb9",
          "message": "refactor: merge the statdb mobs and mobkills web pages into one (merges PR #206, addresses #205)\n\nThe mobs web page now has every column of a kill: time, level, mob, the\nXP columns, flags, gold and the mapper room link, newest first, with the\nmob summary above it. The separate mobkills web page and its route are\nremoved; the text commands are unchanged.\n\nA room of 0 or -1 shows blank. Unset levels show as they did on the old\n/mobs page. The single-letter S column is replaced by Flags, which lists\nevery special-kill letter.\n\nAddresses #205\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T16:41:55Z",
          "tree_id": "6b8e552eac031a3124d277914a7586d5401141cb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/62fc0476ffe49078bfb92c338048b7607e750eb9"
        },
        "date": 1795797751861,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3604811.4440921433,
            "unit": "iter/sec",
            "range": "stddev: 3.425449160230641e-8",
            "extra": "mean: 277.4070198980534 nsec\nrounds: 199721"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 193182.54544324588,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013030993470742606",
            "extra": "mean: 5.176451100722166 usec\nrounds: 106975"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1affdb6bc8a3b3e594abede34ace830c1c4b8acf",
          "message": "feat: supply map markers and terrain colours for Aardwolf rooms (merges PR #212, addresses #207)\n\nRegister a room marker callback and a terrain colour map with the core\nmapper. Details give $ shop, B bank, H healer, T trainer, Q questor,\nP pk and G graffiti. The 18 terrain colours are reasonable picks, not\nsourced from the MUSHclient mapper. Docs list both tables.\n\nAddresses #207\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T21:19:00Z",
          "tree_id": "bb61ed8a8c18be308f2905cdfdab25471e9995cc",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1affdb6bc8a3b3e594abede34ace830c1c4b8acf"
        },
        "date": 1795814372918,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3177099.8659633105,
            "unit": "iter/sec",
            "range": "stddev: 4.290507240072333e-8",
            "extra": "mean: 314.7524604791721 nsec\nrounds: 191976"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 168405.87081459898,
            "unit": "iter/sec",
            "range": "stddev: 8.594600766150929e-7",
            "extra": "mean: 5.938035266602539 usec\nrounds: 175747"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "817ebf8a3ef36555498c8e8bae388de33d118c6d",
          "message": "feat: offer campaign, GQ and quest targets as web data providers (merges PR #213, addresses #209)\n\nThe cp and gq plugins each register a mobsleft table and a summary\njson provider; the quest plugin registers a current json provider.\nEach raises web.provider.changed when its state changes, and returns\nan empty table or null fields when nothing is active. The three\nplugins now depend on plugins.core.web, and their docs list each\nprovider's topic and fields.\n\nAddresses #209\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T21:36:54Z",
          "tree_id": "4f0a09fec6997f1b6032bf799aad0abf15b44c92",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/817ebf8a3ef36555498c8e8bae388de33d118c6d"
        },
        "date": 1795815449386,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4058230.264898714,
            "unit": "iter/sec",
            "range": "stddev: 1.931393008690224e-8",
            "extra": "mean: 246.41282892432378 nsec\nrounds: 41210"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 220533.98402547388,
            "unit": "iter/sec",
            "range": "stddev: 4.769942191123686e-7",
            "extra": "mean: 4.534448531453955 usec\nrounds: 113341"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "166c303863a96de9767d89a4d7396d6844b19fcf",
          "message": "feat: offer the character vitals as a web data provider (merges PR #214, addresses #210)\n\nThe connect plugin registers a JSON provider, aardwolf.connect.vitals,\nbuilt from the GMCP char.vitals, char.maxstats, char.status and\nchar.base data (hp, mana, moves with maxima, level, tier, remorts, tnl,\nalignment, state, position, enemy and enemy percentage). A field not\nsent yet is null. It raises web.provider.changed once per package and on\nMUD disconnect. The fields are documented in docs/plugins/connect.md.\n\nuv.lock moves bastproxy to current core main, which has\nweb.provider.add and brings websockets in transitively. That bump\nremoved core's private _html_line, so\ntest_the_core_renderer_shows_the_escaped_text now builds its to_html\nfrom the current core renderer; its assertions are unchanged.\n\nAddresses #210\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T21:42:01Z",
          "tree_id": "cabeef538eea47ad0ec49354ddd1d451884faa27",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/166c303863a96de9767d89a4d7396d6844b19fcf"
        },
        "date": 1795815758669,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3667091.1502274442,
            "unit": "iter/sec",
            "range": "stddev: 4.0522373929998905e-8",
            "extra": "mean: 272.6957032246054 nsec\nrounds: 196310"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 185922.19313955857,
            "unit": "iter/sec",
            "range": "stddev: 0.0000017350927980105337",
            "extra": "mean: 5.37859404040792 usec\nrounds: 107608"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8bc7903025825619f14cf101f2fece69acd8adbb",
          "message": "feat: offer session stats and milestones as web data providers (merges PR #215, addresses #211)\n\nstatmn registers a JSON provider, aardwolf.statmn.session, with the\ntotals since the MUD connection opened (xp, gold, qp, tp, kills, quests,\ncampaigns, gqs, levels) and the session start. The totals come from the\nstats database through window_stats and are null before the first\nconnect or without a database. It raises web.provider.changed on\nconnect, kill, quest, campaign, GQ and level gain.\n\nstatdb registers a table provider, aardwolf.statdb.milestones, with the\n200 newest named milestones in the columns of the milestones page, which\nis unchanged. It raises web.provider.changed when a milestone is added.\n\nThe provider page paths in the cp, gq, quest and connect docs now start\nwith /data, and uv.lock pins the core that serves them there.\n\nAddresses #211\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-27T22:28:04Z",
          "tree_id": "83c817ba182db455e68de74c1515e8e6e7647e6c",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/8bc7903025825619f14cf101f2fece69acd8adbb"
        },
        "date": 1795818522655,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5099570.287017811,
            "unit": "iter/sec",
            "range": "stddev: 1.5567321637044023e-8",
            "extra": "mean: 196.09495383282427 nsec\nrounds: 53718"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 265165.867528099,
            "unit": "iter/sec",
            "range": "stddev: 5.650493833827863e-7",
            "extra": "mean: 3.771224438960012 usec\nrounds: 141925"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "dd0edfab4eb640dae8232467471feb276762e1e7",
          "message": "feat: show each bar's value on the statdb charts (merges PR #216, addresses #208)\n\nWrite each bar's value in the bar near its top in white, running\nvertically when it is too wide for the bar. A bar too short to hold its\nvalue, including a zero bar, shows it just above the bar in dark text.\nThe tooltip stays.\n\nAddresses #208\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-28T11:09:10Z",
          "tree_id": "3445650d5da14665c6ebd1cc2e24ee1628f03126",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/dd0edfab4eb640dae8232467471feb276762e1e7"
        },
        "date": 1795864181905,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2979585.2041151985,
            "unit": "iter/sec",
            "range": "stddev: 4.7016128187396176e-8",
            "extra": "mean: 335.6171854454334 nsec\nrounds: 197668"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163044.10597602566,
            "unit": "iter/sec",
            "range": "stddev: 9.992812138028035e-7",
            "extra": "mean: 6.133309720174994 usec\nrounds: 173011"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0080128d87dadd68c6e4e66fe9765575dcb552b0",
          "message": "feat: give every Aardwolf table column and report label its full name (merges PR #218, addresses #217)\n\nAdd a long name to every abbreviated statdb and mapper table column\nthrough the core column `long` field, and spell out the statdb summary,\nshow_level and comparison labels (Ave Bonus, Blessing and Battle Learn\nTrains, /campaign, /global quest, Powerups). A test walks every declared\ntable so a new abbreviated column without a long name fails. Bump uv.lock\nto the core that has `long`. The plugin docs list the columns with their\nlong names.\n\nAddresses #217\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-28T22:51:17Z",
          "tree_id": "3127cdcc5d3a1ec9bff48cebaf5238f4a9ce02ac",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/0080128d87dadd68c6e4e66fe9765575dcb552b0"
        },
        "date": 1795906309502,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3905579.3414781434,
            "unit": "iter/sec",
            "range": "stddev: 3.0506100249493264e-8",
            "extra": "mean: 256.04395982428827 nsec\nrounds: 199721"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 218939.79834766046,
            "unit": "iter/sec",
            "range": "stddev: 4.208458941547561e-7",
            "extra": "mean: 4.567465611766358 usec\nrounds: 113469"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "491014906631a755c8ab509f240a89cadf078e3e",
          "message": "fix: mutation testing stops before any mutant on a test that parses the hunger source (merges PR #220, addresses #219)\n\nfix: skip the hunger source-parsing test under mutmut so the stats run passes (addresses #219)\n\nmutmut runs the selected tests against a trampolined copy of src/. The test\nthat parses hunger/plugin/_hunger.py with ast fails there, and -x stops the\nrun before any mutant is checked. Add a shared skip_under_mutmut marker\n(MUTANT_UNDER_TEST) and apply it to that test; document it in ci-cd-testing.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-29T15:54:59Z",
          "tree_id": "3a2b253bc8c267097db19b08953ed4375e1cb3e1",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/491014906631a755c8ab509f240a89cadf078e3e"
        },
        "date": 1795967728273,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5779818.711393868,
            "unit": "iter/sec",
            "range": "stddev: 1.2826573813748975e-8",
            "extra": "mean: 173.01580723088784 nsec\nrounds: 59190"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 291057.6450650855,
            "unit": "iter/sec",
            "range": "stddev: 3.6913786175266385e-7",
            "extra": "mean: 3.4357455196766358 usec\nrounds: 150603"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "397c753bd8c4d9ed26447eefa61672d20e69abb3",
          "message": "fix: read a typed cp or gq check that uses an abbreviation (merges PR #222, addresses #221)\n\nThe cp plugin had no watch on typed commands, so a check the player\ntyped (such as `cp c`) was never read and the mobs left kept the result\nof the plugin's own last check. cp now watches typed check and info\ncommands, accepting `cp` or `camp`..`campaign` with a prefix of `check`\nor `info`, in any case. The gq watch is now case-insensitive too.\n\nThe accepted abbreviations are not yet verified on the MUD.\n\nAddresses #221\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-29T17:34:10Z",
          "tree_id": "2f3e4f1ec056963e1e8324eb5217280b1ca14558",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/397c753bd8c4d9ed26447eefa61672d20e69abb3"
        },
        "date": 1795973683698,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3918688.778174413,
            "unit": "iter/sec",
            "range": "stddev: 3.1867368353234155e-8",
            "extra": "mean: 255.18739981843282 nsec\nrounds: 192419"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 216517.7450731165,
            "unit": "iter/sec",
            "range": "stddev: 5.958178591554226e-7",
            "extra": "mean: 4.6185590915992 usec\nrounds: 113341"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a8f419276121ef9758f379a2a445cf7541bbc21f",
          "message": "feat: a walk opens a closed door or reports a blocked one (merges PR #223)\n\nThe mapper plugin watches Aardwolf's closed-door, magical-ward and\nlocked-door lines while a walk is walking and reports them to core\nthrough walk.refusal.set: closed (with open <dir>) or blocked. A\npre-step hook sends open <dir> before a move through a door the exits\ntag shows closed, unless the character is affected by pass door. Without\nexit tags, the refusal triggers alone handle doors. The plugin only\nsends open <dir>, never unlock, pick or key commands, and turns on no\nMUD option. Magic walls bounce you back also reports blocked (meaning\nunverified on the MUD).\n\nThe expected trigger and callback sets in test_after_load_registers and\ntest_refused_command_does_not_stop_load grow by the new names; nothing\nwas removed.\n\nAddresses endavis/bastproxy#892\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-29T19:15:17Z",
          "tree_id": "b543543ac1281ac8ec57addba6eaba9fdd727f00",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a8f419276121ef9758f379a2a445cf7541bbc21f"
        },
        "date": 1795979756216,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2979218.3248198596,
            "unit": "iter/sec",
            "range": "stddev: 4.2951005726998304e-8",
            "extra": "mean: 335.6585154129198 nsec\nrounds: 194970"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170161.11689145758,
            "unit": "iter/sec",
            "range": "stddev: 9.039299780155884e-7",
            "extra": "mean: 5.876783240896804 usec\nrounds: 175439"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "94b3c9f5f9f457f745c0cd0de1a777d33ba68528",
          "message": "fix: a typed cp check or cp info hides its own output (merges PR #225, addresses #224)\n\n* fix: a typed cp check or cp info shows its output\n\nThe watches added in #222 turn on the check and info trigger groups for a\ntyped command too, and the triggers in those groups omitted their lines, so\nthe player saw nothing. The triggers no longer pass omit; a queued command is\nstill hidden by the mudcmds hide window. TriggerSpec.omit now only marks the\nlines that open that window.\n\nAddresses #224\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* test: cover a typed cp ch and correct the cp watch note\n\nAdd \"cp ch\" to the typed-check cases, and replace the docs note that\ncalled the cp_check watch not ported: #221 reads typed checks and info\nthrough watches, and #224 keeps their output visible.\n\nAddresses #224\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-29T22:06:57Z",
          "tree_id": "a196b107378beeb6d443f9e4066c4cdb03c2ed84",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/94b3c9f5f9f457f745c0cd0de1a777d33ba68528"
        },
        "date": 1795990048320,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4172077.111954097,
            "unit": "iter/sec",
            "range": "stddev: 3.9499302717213097e-8",
            "extra": "mean: 239.6887624954815 nsec\nrounds: 190913"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 215959.66773162008,
            "unit": "iter/sec",
            "range": "stddev: 5.432239912419878e-7",
            "extra": "mean: 4.630494251559655 usec\nrounds: 113857"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2628f90ff66630e39d744a002b2f99200fdeff80",
          "message": "chore(deps): Bump cyclonedx-bom from 8.0.1 to 9.0.0 (merges PR #229)\n\nBumps [cyclonedx-bom](https://github.com/CycloneDX/cyclonedx-python) from 8.0.1 to 9.0.0.\n- [Release notes](https://github.com/CycloneDX/cyclonedx-python/releases)\n- [Changelog](https://github.com/CycloneDX/cyclonedx-python/blob/main/CHANGELOG.md)\n- [Commits](https://github.com/CycloneDX/cyclonedx-python/compare/v8.0.1...v9.0.0)\n\n---\nupdated-dependencies:\n- dependency-name: cyclonedx-bom\n  dependency-version: 9.0.0\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-11-30T11:40:37Z",
          "tree_id": "7da25dbf0295558077ab7e7004a096fbb136263a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2628f90ff66630e39d744a002b2f99200fdeff80"
        },
        "date": 1796038881313,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3097225.989613128,
            "unit": "iter/sec",
            "range": "stddev: 5.175173606223555e-8",
            "extra": "mean: 322.86956242573353 nsec\nrounds: 199641"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 172962.63313602487,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010016847461566484",
            "extra": "mean: 5.781595607494939 usec\nrounds: 179212"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "c3c62bae62de0057bbcf955cbe53e0968030c076",
          "message": "chore: synchronize with pyproject-template c414996 (merges PR #232, addresses #231)\n\nSyncs the following template improvements (f641847...c414996):\n- endavis/pyproject-template#1314, #1317, #1318 (placeholder-free CHANGELOG; doc tests skip root CHANGELOG.md)\n- endavis/pyproject-template#1320 (heredoc hint when a data heredoc body trips a hook block)\n- endavis/pyproject-template#1322, #1331 (CI test durations, job timeouts, JUnit artifacts, run summary, cache logging)\n- endavis/pyproject-template#1324 (load the dangerous-command hook once per test module)\n- endavis/pyproject-template#1328 (implement-issue branch-update procedure, scoped --force rule)\n- endavis/pyproject-template#1332, #1348 (ci-triage skill and doit ci_timings)\n- endavis/pyproject-template#1338 (Dependabot runs Monday 00:01 UTC)\n- endavis/pyproject-template#1345, #1350 (doit test sizes and divides xdist workers; ADR-9032)\n- endavis/pyproject-template#1346 (doit cleanup removes read-only files on Windows)\n- endavis/pyproject-template#1347 (template-sync: minor bumps in sync, majors via Dependabot)\n- endavis/pyproject-template#1349 (coverage job may need jobs besides setup)\n- dev-dependency floor bumps; cyclonedx-bom >=9.0.0 matches the lock from #229\n\nAlso resets CHANGELOG.md to an empty Unreleased section per the\nconsumer note for #1313, and records c414996 as the sync point.\n\nAddresses #231\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sfDPSKXSDeDRHWmsx4\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T15:54:26Z",
          "tree_id": "65aba97887338c484356c46327d3971608c5a38a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/c3c62bae62de0057bbcf955cbe53e0968030c076"
        },
        "date": 1796054110185,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3025964.5415711193,
            "unit": "iter/sec",
            "range": "stddev: 4.7670726034664826e-8",
            "extra": "mean: 330.47313881635483 nsec\nrounds: 195810"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 168034.4260457315,
            "unit": "iter/sec",
            "range": "stddev: 8.429964274718234e-7",
            "extra": "mean: 5.95116145859209 usec\nrounds: 174887"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "74ed1c5a7c08544104892f343920f5d71d458eaf",
          "message": "feat: walk continent grids by coordinates when core finds no path (merges PR #233, addresses #230)\n\nWhen core's walkto or next fails with \"no path\" from a continent cell,\nsend plain grid moves one at a time toward a nearby stored connecting\nroom, checking each arrival's coordinates, then hand over to core's\nwalk.start. goto from a continent cell with no path now suggests walkto.\nGrid moves are sent, never stored as exits. Refused moves try the other\naxis, then the next candidate, then stop with a reason.\n\nAddresses #230\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T18:21:51Z",
          "tree_id": "b923c1ad5e92cab4d4f646cf7a55e2df58d2089f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/74ed1c5a7c08544104892f343920f5d71d458eaf"
        },
        "date": 1796063000140,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3838344.0037232796,
            "unit": "iter/sec",
            "range": "stddev: 3.1853698410409894e-8",
            "extra": "mean: 260.5290195537392 nsec\nrounds: 197746"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 218472.0883563759,
            "unit": "iter/sec",
            "range": "stddev: 4.3588060449309047e-7",
            "extra": "mean: 4.577243745520392 usec\nrounds: 114117"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "166287188123c11b55a52dc9b90eee0cd4aee50f",
          "message": "feat: prefer cexits on a tie and open only the current room's door (merges PR #234)\n\nfeat: prefer custom exits on a tie and open a goto door in the current room\n\nThe mapper plugin registers exit.preference.register with a callback\nthat marks custom exits (is_cexit) as preferred, so on an equal cost\nthe path search takes the cexit over a plain exit to the same room.\nThe callback is unregistered on unload.\n\nThe pre-step callback now opens a closed door only for a step that\nleaves the room the character stands in, since goto asks it for every\nstep. The plugin sets its current room before room.current.set so a\nwalk step sees the arriving room. A walk ending no longer drops the\ncurrent room's closed set; a room change with no exits line since the\nlast one does. The exits line arriving before the room's GMCP move is\nunverified on the MUD and noted under Limitations.\n\ntest_disconnect_and_walk_end_forget_the_closed_set is replaced by a\ntest that a walk end keeps the closed set and a disconnect forgets it.\nThe expected callback sets in the load and unload tests grow by\npreference; nothing was removed. The bastproxy pin in uv.lock moves to\ncore 8059f0f0.\n\nAddresses endavis/bastproxy#896\nAddresses endavis/bastproxy#895\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T19:30:11Z",
          "tree_id": "6556190d44f0ae39e040e02ae244f460b91464f3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/166287188123c11b55a52dc9b90eee0cd4aee50f"
        },
        "date": 1796067050841,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5657821.748754993,
            "unit": "iter/sec",
            "range": "stddev: 4.497664457864543e-8",
            "extra": "mean: 176.74646611481714 nsec\nrounds: 59436"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270173.8133034265,
            "unit": "iter/sec",
            "range": "stddev: 0.0000030244703632563746",
            "extra": "mean: 3.701320967317144 usec\nrounds: 150830"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "93153af5a38cd799763c974ef9e4981d3557a691",
          "message": "feat: supply assumed continent grid exits to the core path search (merges PR #236, addresses #235)\n\nRegister a continent provider with exit.extra.register on load and\nunregister it on unload. The provider derives each continent area's\nwidth, base and bounds from the stored rooms, skips areas that do not\nfit uid = base + y * width + x, and returns assumed n/s/e/w exits whose\ntouid is the neighbour's formula uid. Nothing assumed is stored. A\nrefused or unanswered assumed step is reported blocked so core reroutes.\nThe #230 grid walk stays for areas the provider skips. Bump the\nbastproxy pin to include PR #906. Document the provider in\ndocs/plugins/mapper.md.\n\nAddresses #235\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T20:36:07Z",
          "tree_id": "d50e22a2438740cb3addaee811312fdbdc30112c",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/93153af5a38cd799763c974ef9e4981d3557a691"
        },
        "date": 1796071008892,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3126190.3428328363,
            "unit": "iter/sec",
            "range": "stddev: 4.230799450181861e-8",
            "extra": "mean: 319.87815530574426 nsec\nrounds: 194213"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 165342.80279013922,
            "unit": "iter/sec",
            "range": "stddev: 8.891915605958766e-7",
            "extra": "mean: 6.048040695604069 usec\nrounds: 171763"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "42a5f2ee963bbcb8cf293c71e37f3c4e6bc550f8",
          "message": "feat: give the quest web provider display hints (merges PR #238, addresses #237)\n\n* feat: give the quest web provider display hints\n\nThe current-quest web provider now registers with the core hints\n(title, fields, countdown on the epoch end time, open_on_change, empty)\nso a webclient window can show the quest without raw field names. The\nprovider returns None unless a quest is active, so the empty text shows\nbefore a quest and after it completes, fails or times out. quest_current\nis unchanged. Bumps the bastproxy pin to include core PR #908.\n\nThree plugin tests that asserted the old web snapshot now assert None;\nnew tests cover the hints and the end-of-quest snapshots.\n\nAddresses #237\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: import core inside the quest hints test\n\nThe quest libs test imported read_hints from core at module level.\nImporting bastproxy raises unless BASTPROXY_HOME is set, so collection\nfailed in CI and broke later imports of the package. The test now sets\nBASTPROXY_HOME to tmp_path and imports inside the test, as the other\nplugin tests do.\n\nAddresses #237\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-11-30T21:10:08Z",
          "tree_id": "68a8dadde33efb0326fcc7f4511b7179273a04d7",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/42a5f2ee963bbcb8cf293c71e37f3c4e6bc550f8"
        },
        "date": 1796073051440,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3797028.0868273815,
            "unit": "iter/sec",
            "range": "stddev: 3.2409130610969356e-8",
            "extra": "mean: 263.36386698565434 nsec\nrounds: 195046"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 219091.76423639266,
            "unit": "iter/sec",
            "range": "stddev: 4.859090319050687e-7",
            "extra": "mean: 4.564297537542459 usec\nrounds: 112448"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a21f868b529f61150ae5b9810e9eec005b2b3797",
          "message": "feat: send the quest window as a structured view (merges PR #241, addresses #240)\n\nThe quest provider now registers as a view provider and builds its\nsnapshot with core's ViewBuilder: target, area, room and the time left\nas a countdown span, with Aardwolf colours. No active quest still gives\nNone, so the window shows the empty text and auto-hides. The hints keep\ntitle, open_on_change and empty; fields and countdown are dropped.\n\nBumps the locked bastproxy to 06a06fc2, which adds views and the\ncountdown span.\n\nAddresses #240\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T09:15:16Z",
          "tree_id": "9370df5590010da0bdd26a8033c07108087c5ca7",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a21f868b529f61150ae5b9810e9eec005b2b3797"
        },
        "date": 1796202957427,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5012226.703793033,
            "unit": "iter/sec",
            "range": "stddev: 1.9806876984465628e-8",
            "extra": "mean: 199.51212486922108 nsec\nrounds: 52615"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270002.66788210435,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012101112020366374",
            "extra": "mean: 3.7036671076029744 usec\nrounds: 142878"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "97b925b8d1c477b41f6ff803b48f47b6b733fffd",
          "message": "feat: give every web data provider a readable title (merges PR #243, addresses #242)\n\nPass a title to web.provider.add for the gq, cp, statmn, connect and\nstatdb providers so clients show a name even without hints. Relies on\ncore d8dedb9e, which sends a provider's title without hints; the core\nlock pin is updated to it.\n\nAddresses #242\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T13:22:49Z",
          "tree_id": "0c73ba17aca0744ee3b79062ea6e1662dd27d32d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/97b925b8d1c477b41f6ff803b48f47b6b733fffd"
        },
        "date": 1796217812766,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3871419.8969983123,
            "unit": "iter/sec",
            "range": "stddev: 3.5182737312290894e-8",
            "extra": "mean: 258.30316178706045 nsec\nrounds: 193462"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 211496.41872301392,
            "unit": "iter/sec",
            "range": "stddev: 6.4088981325181e-7",
            "extra": "mean: 4.728212449354279 usec\nrounds: 122175"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "813c0013d54cac2ef5f355b3cf9bb21e743c33e2",
          "message": "fix: describe the quest details the status event carries during a quest (merges PR #246, addresses #244)\n\nThe status event raised the GMCP status message but described only action,\nstatus and wait, so core warned on every status message during a quest.\nDescribe targ, room, area, time, timer and target, and add a test that a\nstatus message with those keys is fully described.\n\nAddresses #244\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T13:44:54Z",
          "tree_id": "176de466631e86715b7c5f622167a19851cbb065",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/813c0013d54cac2ef5f355b3cf9bb21e743c33e2"
        },
        "date": 1796219139975,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5006372.816372427,
            "unit": "iter/sec",
            "range": "stddev: 1.5179889051629486e-8",
            "extra": "mean: 199.74541183382965 nsec\nrounds: 52849"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 263971.8162277792,
            "unit": "iter/sec",
            "range": "stddev: 5.138274406592661e-7",
            "extra": "mean: 3.7882832125423116 usec\nrounds: 141844"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "45804e86cc78c933a769860b62dfe276d8814f20",
          "message": "feat: sync the saved quest with the MUD's quest status message (merges PR #248, addresses #245)\n\nA GMCP comm.quest status message now updates the saved quest state, so a\nquest that ended or started while the proxy was down shows correctly in\nthe quest window. Message meanings follow\nhttps://www.aardwolf.com/wiki/index.php/Clients/GMCP.\n\n- an active status for a new target starts a fresh state; the same target\n  refreshes the end time without resetting the start time or level\n- a missing target never overwrites the saved target, room or area\n- a killed status sets the killed time once\n- a ready status ends a saved active quest as outcome unknown, without\n  comp or failed events, so statistics are not misled\n\nThe connect plugin already requests the quest status after connecting.\n\nAddresses #245\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T14:14:30Z",
          "tree_id": "d8db9dbe893be3b541207f2e14e7d7465a6831f7",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/45804e86cc78c933a769860b62dfe276d8814f20"
        },
        "date": 1796220907883,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2985599.0610489976,
            "unit": "iter/sec",
            "range": "stddev: 8.6767136884914e-8",
            "extra": "mean: 334.9411557118616 nsec\nrounds: 199243"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 173925.5919651424,
            "unit": "iter/sec",
            "range": "stddev: 8.656836849839331e-7",
            "extra": "mean: 5.749585145585802 usec\nrounds: 183151"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d194050b9c4dea3c3b6205f2be537c17c6137c31",
          "message": "feat: quest warning event and the between-quest states in the quest window (merges PR #250, addresses #247, #249)\n\n* feat: raise a quest warning event when the quest is about to run out of time\n\nThe quest plugin now handles the comm.quest warning message\n({\"action\": \"warning\", \"time\": 5}, see\nhttps://www.aardwolf.com/wiki/index.php/Clients/GMCP). It raises\nev_plugins.aardwolf.quest_warning with the message's action and time, and\nrefreshes the saved quest's end time to now plus the minutes left, as the\nstatus sync does. With no active saved quest it raises the event and\nchanges nothing else.\n\nAddresses #247. Lands in the same pull request as #249.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: show the wait for the next quest and when a quest is available in the quest window\n\nThe quest window now stays visible between quests, as the old bastmush quest\nminiwindow did. After comp, fail, timeout or a status reply with wait, it shows\n\"Next quest:\" with a countdown to the time the next quest can be taken. After\nready or a status reply of ready, it shows \"You can quest again!\" in black on\nred. Starting a quest replaces either state, and the snapshot is only empty\nwhen nothing is known. Message meanings are from\nhttps://www.aardwolf.com/wiki/index.php/Clients/GMCP (comm.quest).\n\nThe state is saved in the quest state under between and nextquest, so it\nsurvives a proxy restart, and neither key appears in any event payload. A ready\nmessage that arrives while a stale quest is still saved ends it as\noutcome_unknown, as the status sync already does.\n\nExisting tests that asserted an empty snapshot after a quest ended now assert\nthe waiting or available view.\n\nAddresses #249.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T15:22:36Z",
          "tree_id": "13a193c30f021525741809e1374651af1c52fc5b",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/d194050b9c4dea3c3b6205f2be537c17c6137c31"
        },
        "date": 1796224998531,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3049927.2296420415,
            "unit": "iter/sec",
            "range": "stddev: 4.741277119927765e-8",
            "extra": "mean: 327.8766753124684 nsec\nrounds: 200000"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 172480.16898375086,
            "unit": "iter/sec",
            "range": "stddev: 9.629928675607572e-7",
            "extra": "mean: 5.7977679746719675 usec\nrounds: 180963"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ae5b05c8f171dfbe339f4cd0b337f366648fc85d",
          "message": "feat: show the global quest window as a structured view (merges PR #253, addresses #251)\n\nThe aardwolf.gq.summary provider is now a view provider. It shows\n\"GQuest Available\" when a gquest is declared, a waiting line once\njoined, and \"GQuest mobs left: N\" with a count/mob/location table once\nstarted, with an extended-time marker. With nothing declared or joined\nthe snapshot is None, so the window hides and opens on a declaration.\naardwolf.gq.mobsleft still serves its table.\n\nAddresses #251\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T20:27:05Z",
          "tree_id": "e25d8b421b59435a9216b8552646d3fe73f050a3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ae5b05c8f171dfbe339f4cd0b337f366648fc85d"
        },
        "date": 1796243265618,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2805135.7718742834,
            "unit": "iter/sec",
            "range": "stddev: 1.1601328371807705e-7",
            "extra": "mean: 356.4889835374487 nsec\nrounds: 198453"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 165657.22555088275,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013833606875083337",
            "extra": "mean: 6.036561319161072 usec\nrounds: 176992"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "dc4136445d08f641255ba1109fedf311c103f65a",
          "message": "feat: show the campaign window as a structured view (merges PR #254, addresses #252)\n\naardwolf.cp.summary is now a view provider: on a campaign it shows the\nmobs-left header, a mob table with dead mobs dimmed, and a footer with an\nauto-format countdown to the campaign end and the level; off a campaign it\nstays visible with a line saying whether a campaign can be taken. The\nmobsleft table provider is unchanged. The limit lines and level gain now\nraise a summary change.\n\nAddresses #252\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-02T20:45:35Z",
          "tree_id": "bfe9fc172db003b8a951ddb1c567447748df8246",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/dc4136445d08f641255ba1109fedf311c103f65a"
        },
        "date": 1796244395728,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2929104.450473108,
            "unit": "iter/sec",
            "range": "stddev: 6.173620118778417e-8",
            "extra": "mean: 341.4012770485123 nsec\nrounds: 191976"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 170135.65093207516,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012038530941780081",
            "extra": "mean: 5.8776628797173105 usec\nrounds: 178859"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1a6e011441fbef1e2adca8a3990b2bc52563d9a1",
          "message": "feat: capture the minimap and show it in a web client window (merges PR #260, addresses #257)\n\nAdd the aardwolf minimap plugin. It asks a102 for the MAPTAGS option,\ncaptures each <MAPSTART>..<MAPEND> block with its colours, gags the\nblock behind a setting (default on), and offers the latest map as the\naardwolf.minimap.map view provider. The option request is released\nwhen the plugin unloads.\n\nAddresses #257\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T00:44:03Z",
          "tree_id": "e78fef6f9277d29867ffbdc8ccb3dc3235a343eb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1a6e011441fbef1e2adca8a3990b2bc52563d9a1"
        },
        "date": 1796258681032,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3703747.5964273307,
            "unit": "iter/sec",
            "range": "stddev: 3.75974024538048e-8",
            "extra": "mean: 269.99680025836784 nsec\nrounds: 193125"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 218492.8427639168,
            "unit": "iter/sec",
            "range": "stddev: 5.523789997280419e-7",
            "extra": "mean: 4.576808957904895 usec\nrounds: 113598"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ae59f80e62ce6be64dfda63ab48ed32fcf15c0a8",
          "message": "feat: only highlight scanned target mobs in their own area (merges PR #261, addresses #256)\n\nscanh matched campaign, global quest and quest targets by name alone, so a\nsame-named mob in another area was highlighted. Keep each target's location,\ntrack the current area from GMCP, and drop a target whose location resolves to\na different area. Room-based locations resolve through the mapper API; an\nunresolved location or an unknown current area keeps the name-only match.\n\nAddresses #256\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T12:34:01Z",
          "tree_id": "9ee744ddcd4ce52b735ccd48c9d4abc50d44ed56",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ae59f80e62ce6be64dfda63ab48ed32fcf15c0a8"
        },
        "date": 1796301279865,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5692427.516266003,
            "unit": "iter/sec",
            "range": "stddev: 1.2094393753214576e-8",
            "extra": "mean: 175.67197775334319 nsec\nrounds: 57717"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 283287.64899560245,
            "unit": "iter/sec",
            "range": "stddev: 4.522192562754912e-7",
            "extra": "mean: 3.5299809347336684 usec\nrounds: 148149"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e12155d9cf029c0c016594e9f65deb8297c8e18d",
          "message": "feat: fill the mapper's area names from the areas keywords command (merges PR #263, addresses #262)\n\nAdd a readareas mapper command and an automatic run that send\n\"areas keywords\", read the reply through a mudcmds hide window, and\nwrite each area's keyword, name and level range into the core mapper.\nStored names and flags are kept; from, to and lock go into details, and\na GMCP room.area update keeps them. The automatic run is guarded by the\nautoareas setting, the character being active, one run per unknown\nzone, no read in progress and a 10 minute cooldown.\n\nAddresses #262\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T12:58:45Z",
          "tree_id": "7d3b6f61e7de9fd299d2809c2bedec77a25fa0d8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e12155d9cf029c0c016594e9f65deb8297c8e18d"
        },
        "date": 1796302757903,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4229505.845299094,
            "unit": "iter/sec",
            "range": "stddev: 2.3568109640207835e-8",
            "extra": "mean: 236.43423997426441 nsec\nrounds: 43413"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 219065.09654134617,
            "unit": "iter/sec",
            "range": "stddev: 6.576834592496121e-7",
            "extra": "mean: 4.564853168251113 usec\nrounds: 114890"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f51e2b1f6aeab4bd2b2444d48cd161c977eecf65",
          "message": "feat: drop the separate mobs-left windows for campaigns and global quests (merges PR #264, addresses #255)\n\nThe summary views already contain the mobs-left table, so the web client\nlisted two windows per feature that showed the same mobs. Stop\nregistering the aardwolf.cp.mobsleft and aardwolf.gq.mobsleft web data\nproviders and delete their constants, the cp row helper and exports.\nThe mobs-left events, the summary views and scanh are unchanged.\n\nAddresses #255\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T14:16:42Z",
          "tree_id": "eb84f21371722c2a5a043298f0006ee203f587a4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f51e2b1f6aeab4bd2b2444d48cd161c977eecf65"
        },
        "date": 1796307452558,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5103768.718442437,
            "unit": "iter/sec",
            "range": "stddev: 1.4524786263900512e-8",
            "extra": "mean: 195.9336433852314 nsec\nrounds: 53088"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270124.3975960889,
            "unit": "iter/sec",
            "range": "stddev: 5.19227267343847e-7",
            "extra": "mean: 3.7019980753285315 usec\nrounds: 143144"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7e29100adbbe6b64f5b8ccf75871ed3b5f585505",
          "message": "fix: read the indented areas list and register its line listener once at load (merges PR #267, addresses #265)\n\nThe areas keywords reply starts with an indented \"[ Listing all areas ...\"\nline, so the start regex never matched: nothing was hidden or read and the\ncommand timed out. The start, header, dash and lock-note patterns now allow\nleading whitespace.\n\nThe all-lines listener was registered inside the event that starts the read,\nwhich logged an out-of-order warning. It is now registered once at load and\ngated on a reading flag.\n\nAddresses #265\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T14:59:35Z",
          "tree_id": "b3799bdd8338be0a99add147bebbae60997c5555",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/7e29100adbbe6b64f5b8ccf75871ed3b5f585505"
        },
        "date": 1796310018127,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4029276.093225507,
            "unit": "iter/sec",
            "range": "stddev: 2.9805456101589864e-8",
            "extra": "mean: 248.18353889457157 nsec\nrounds: 198887"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 214760.29296193566,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011224507177809816",
            "extra": "mean: 4.656354236661621 usec\nrounds: 113084"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1e9ad059842b35135b405310d82c670cc540a70a",
          "message": "feat: pad the minimap so the player's # is always in the centre (merges PR #268, addresses #266)\n\n* feat: pad the minimap so the player's # is always in the centre\n\nThe minimap view now pads the map with spaces so the player's marker is\nthe middle line and the middle column: lines are padded to the widest\nline, each side gets the larger side's lines and columns (at least 3\nlines), and padding sits outside colour codes. A larger map keeps all its\ncontent and a map with no marker is shown unpadded. Only the view is\npadded; the stored map and the gag are unchanged. The docs note that the\nalignment needs a monospace window font.\n\nAddresses #266\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: ask the Map window to centre the padded minimap\n\nbuild_map_view now builds the view with center=True, the view-root flag\ncore added in endavis/bastproxy#945. A web client that knows the flag\ncentres the padded block in the window, so the player's # sits in the\nmiddle of the window rather than of the block alone. uv.lock moves\nbastproxy to the core commit that adds the flag.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: keep the minimap's blank rows by reading the block from the all trigger\n\nOn continents the MUD sends each blank map row as a colour code plus\nspaces. Core strips the trailing spaces, so the row reaches the trigger\nengine as an empty line, and empty lines skip regex triggers\n(endavis/bastproxy#947). The minimap's line trigger therefore never saw\nthose rows: the map lost half its height, and the rows went to the\nclient even with the gag on.\n\nThe minimap now reads the block from core's built-in all trigger, which\nsees every line, empty ones included. Capture is gated on a flag that\nthe start and end triggers set and clear. With the gag on, each\ncaptured line is hidden. The regex line trigger and its group are gone.\nThe owner approved the changes to the existing tests that asserted the\nline trigger and its group toggles.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T16:16:58Z",
          "tree_id": "99a18f434a26e7ba8f7d7b45490ac23df255b655",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1e9ad059842b35135b405310d82c670cc540a70a"
        },
        "date": 1796314660236,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4037311.8890069397,
            "unit": "iter/sec",
            "range": "stddev: 9.472461811704435e-8",
            "extra": "mean: 247.6895586696847 nsec\nrounds: 190913"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 218824.54111118158,
            "unit": "iter/sec",
            "range": "stddev: 5.009036304363972e-7",
            "extra": "mean: 4.569871344969093 usec\nrounds: 113987"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4a6b80c75f24f7d3dbe0d25b77088d994bbbe375",
          "message": "feat: show whether another campaign can be taken in the campaign window (merges PR #270, addresses #259)\n\nAdd a last footer line to the on-campaign view saying \"You may take a\ncampaign at this level.\" or \"You will have to level before you can go on\nanother campaign.\" once the MUD has reported one. cantake now starts as None\n(unknown) in new_state, so no line shows until a cantake or needtolevel line\narrives, and it resets with each new campaign. The cp_comp payload and cp.txt\ncan therefore carry cantake None. The off-campaign view is unchanged.\n\nAddresses #259\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T17:31:29Z",
          "tree_id": "9d81365e9532955db3ad96523e701e55e8ec0c11",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4a6b80c75f24f7d3dbe0d25b77088d994bbbe375"
        },
        "date": 1796319127060,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5447401.311763052,
            "unit": "iter/sec",
            "range": "stddev: 7.110248736299078e-8",
            "extra": "mean: 183.57377082547825 nsec\nrounds: 56001"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 258100.77006310734,
            "unit": "iter/sec",
            "range": "stddev: 0.000001237723248433025",
            "extra": "mean: 3.8744557009864535 usec\nrounds: 146843"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "671cf2172b43adc59b18e4e4ee271c10d814d672",
          "message": "fix: centre the minimap on the player's magenta # instead of the first # in a room (merges PR #272, addresses #271)\n\n* fix: centre the minimap on the player's magenta # instead of the first # in a room\n\nfind_marker took the first # with a non-space neighbour on each side, so a\nwhite ##> room above the player won over the player's own marker. The\nplayer's marker is the only # drawn in bright magenta (@M), so center_map now\nwalks the colour tokens (core colorcode.to.tokens, passed in as an API) and\nmeasures the first magenta # on the visible text, counting @@ as one column.\nWith no magenta # it falls back to the neighbour rule.\n\nAddresses #271\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* test: assert the player's marker line is the centred one\n\nThe white-## test checked the first # on the middle line. With the bug,\nthe middle line is the ## room, whose first # is centred too, so the\ntest passed with or without the fix. It now asserts that the middle line\nholds the player's +-#- and that its # is in the middle column. With the\nmagenta lookup disabled, the test fails.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T18:09:41Z",
          "tree_id": "1900262daf3c81acfe3a7aeb886a68bbb50dca11",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/671cf2172b43adc59b18e4e4ee271c10d814d672"
        },
        "date": 1796321421222,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5112066.145651986,
            "unit": "iter/sec",
            "range": "stddev: 2.0435948520019333e-8",
            "extra": "mean: 195.61562223730994 nsec\nrounds: 53388"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 268624.11204798275,
            "unit": "iter/sec",
            "range": "stddev: 4.925198587210949e-7",
            "extra": "mean: 3.722674008584069 usec\nrounds: 142674"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "898ee5bd77fd7381825e53ad439b1f65fd55cf20",
          "message": "fix: allow another campaign in the cp window after a level gain (merges PR #273, addresses #259)\n\nfix: allow another campaign in the cp window after a level gain (addresses #259)\n\nThe window footer reads cantake, which the MUD only updates in campaign\ncheck and campaign info output, so after a level gain it kept saying the\ncharacter had to level. Aardwolf allows one campaign per level, so a level\nabove the one the campaign was taken at means another can be taken. Set\ncantake on such a level gain; a missing level, a level at or below the\nstored one, or being off a campaign leaves it unchanged.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-03T18:18:28Z",
          "tree_id": "7113d84711cfb87b64a5e6777efa1996b3c3ce82",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/898ee5bd77fd7381825e53ad439b1f65fd55cf20"
        },
        "date": 1796321953208,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3874867.296432685,
            "unit": "iter/sec",
            "range": "stddev: 4.310147493068719e-8",
            "extra": "mean: 258.07335413025083 nsec\nrounds: 191645"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 217635.56751202757,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011946038182652664",
            "extra": "mean: 4.594837192430576 usec\nrounds: 113714"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1a359a0ceac82c8d977731ee8e54eb5774e72a04",
          "message": "feat: turn noexp on after a level and off when a campaign is taken (merges PR #275, addresses #274)\n\nfeat: add aardwolf.noexp to track noexp and send it after a level (addresses #274)\n\nAdd the aardwolf.noexp plugin. It follows the three MUD noexp lines, keeps\nthe state as on, off or unknown, raises noexp_changed on a change and\nexposes state.get and auto.get.\n\nWith the auto setting on (default off) it sends one noexp after a level\ngain when the state is known off, and one more when a campaign starts if\nauto noexp turned it on. It never sends while the state is unknown.\n\nThe campaign window shows a NOEXP line and an auto noexp line with a link\nthat toggles the setting.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T13:32:05Z",
          "tree_id": "6b9bcf5593540dddeab2938960f9e0beff53d6fb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1a359a0ceac82c8d977731ee8e54eb5774e72a04"
        },
        "date": 1796391158472,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3731378.574187872,
            "unit": "iter/sec",
            "range": "stddev: 3.398853647113314e-8",
            "extra": "mean: 267.99746531150305 nsec\nrounds: 193574"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 205720.11397331077,
            "unit": "iter/sec",
            "range": "stddev: 6.301145107129771e-7",
            "extra": "mean: 4.860973390913713 usec\nrounds: 108027"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0679f5d8dfc45fdbe31b2087c26ae8ceee6180e8",
          "message": "fix: keep scan highlights for a target whose room is not mapped yet (merges PR #278, addresses #277)\n\n_resolver guessed that a location no mapped room has was an area name when\nanother location of the same source matched an area. A room the mapper had\nnot received yet was then taken for an area, never equalled the current\narea, and its target was dropped. A location that is neither an area name\nnor a mapped room now resolves to None, which keeps the target matched by\nname. The docs no longer describe the guess.\n\nTests: an unmapped room next to an area-name location keeps its mob; a\nmapped room in another area still drops it. Four existing tests gain the\nmapper areas their other-area targets need; their assertions are unchanged.\n\nAddresses #277\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T17:08:38Z",
          "tree_id": "6775eb1ed6287c5e8a3f0251bbe99c063556fd08",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/0679f5d8dfc45fdbe31b2087c26ae8ceee6180e8"
        },
        "date": 1796404153725,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3034192.011034601,
            "unit": "iter/sec",
            "range": "stddev: 4.096050376767745e-8",
            "extra": "mean: 329.57703281903355 nsec\nrounds: 199243"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163804.70131813202,
            "unit": "iter/sec",
            "range": "stddev: 0.000009633236109023538",
            "extra": "mean: 6.104830886739067 usec\nrounds: 179501"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1fca453bc1d1f6bfcb5ea662da351c07ccf2ca32",
          "message": "fix: let every test import bastproxy without BASTPROXY_HOME set (merges PR #280, addresses #279)\n\nImporting bastproxy raises unless BASTPROXY_HOME is an existing\ndirectory, and a failed first import breaks every later import in that\nprocess. Tests that import it without setting a home passed only when\nthe shell exported one, so the Daily Check failed depending on how\nxdist split the tests across workers.\n\nAdd a session-scoped autouse fixture in tests/conftest.py that points\nBASTPROXY_HOME at a tmp_path_factory directory when it is unset or not\na directory, and restores it at session end. Add a regression test that\nchecks the fixture provides a usable home.\n\nAddresses #279\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T17:27:13Z",
          "tree_id": "a53d2d2995d18aec886a07ec609041e814cde02f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1fca453bc1d1f6bfcb5ea662da351c07ccf2ca32"
        },
        "date": 1796405278261,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5052907.3912311895,
            "unit": "iter/sec",
            "range": "stddev: 1.4921867948465272e-8",
            "extra": "mean: 197.9058634115082 nsec\nrounds: 52640"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 267743.2345262206,
            "unit": "iter/sec",
            "range": "stddev: 4.882382808470995e-7",
            "extra": "mean: 3.7349216377755687 usec\nrounds: 142390"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "dac741ce54e0dacea96e0997adfd65a499ac2517",
          "message": "feat: show the room name at the top of the minimap window (merges PR #282, addresses #281)\n\nThe minimap view now carries the current room's name, read from the cached\nGMCP room.info.name through the core gmcp.value.get API, as a header above\nthe centred map. A new room.info redraws the view so the name is never one\nroom behind. A missing name adds no header. The map centring is unchanged.\n\nAddresses #281\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T17:50:09Z",
          "tree_id": "e121f8e0a64efe6ea76e1d00e89f41bf323e4f1e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/dac741ce54e0dacea96e0997adfd65a499ac2517"
        },
        "date": 1796406643608,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2899715.7817177163,
            "unit": "iter/sec",
            "range": "stddev: 7.551919090360056e-8",
            "extra": "mean: 344.86138479669404 nsec\nrounds: 192308"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 169952.16422195625,
            "unit": "iter/sec",
            "range": "stddev: 9.534143535187024e-7",
            "extra": "mean: 5.884008624297408 usec\nrounds: 176710"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "48620a06866f17c4ac02db7de7824162038f1177",
          "message": "fix: highlight a scanned mob only when its whole name is a target's (merges PR #284, addresses #283)\n\nfix: highlight a scan line only when its mob name is the target's name\n\nname_ends_line accepted any line that ended with a target's name after a\nnon-letter, so \"- Baby Paul Bunyan\" matched the target \"Paul Bunyan\". The\ntext before the name must now be empty once whitespace, dashes and (...)\nor [...] flag groups are removed.\n\nAddresses #283\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T18:59:17Z",
          "tree_id": "9085d0fc26e35050f4c5e441a3ae2242ec237fdd",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/48620a06866f17c4ac02db7de7824162038f1177"
        },
        "date": 1796410801636,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5067405.41657228,
            "unit": "iter/sec",
            "range": "stddev: 1.6047045372248298e-8",
            "extra": "mean: 197.3396477672049 nsec\nrounds: 53317"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 266829.2899069897,
            "unit": "iter/sec",
            "range": "stddev: 5.061699564147027e-7",
            "extra": "mean: 3.7477145044630444 usec\nrounds: 142370"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e09783c6bda0fcfac87313f1688ff277ae3d19f1",
          "message": "fix: raise a mobk kill when the corpse is not sacrificed, so cp and gq remove the mob (merges PR #289, addresses #285)\n\nfix: raise a mobk kill at the next prompt when the corpse is not sacrificed\n\nmobk raised its kill event only on a sacrifice or consume, so a kill whose\ncorpse was left alone never reached cp, gq or anything else that listens.\nA pending kill (an xp line was seen) is now raised at the next prompt, or\nwhen the xp line or finisher of a new kill arrives first, so each mob of a\nmulti-kill block gets its own event. A sacrifice after the prompt adds\nnothing, and the GMCP enemy no longer names a pending kill.\n\nAddresses #285\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T20:01:31Z",
          "tree_id": "d9e5287673ddc1681307a0afb8a5a758791ed814",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e09783c6bda0fcfac87313f1688ff277ae3d19f1"
        },
        "date": 1796414527785,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3015935.567684016,
            "unit": "iter/sec",
            "range": "stddev: 5.12969501343911e-8",
            "extra": "mean: 331.5720702773221 nsec\nrounds: 199204"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 171402.81284868193,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010368959187456357",
            "extra": "mean: 5.834209972288036 usec\nrounds: 175747"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d0632cd9f8a3f7a93ac38c74c2a134dc90b25f98",
          "message": "feat: track critical hits and their damage in the combat tracker (merges PR #290, addresses #286)\n\nparse_damage_line returns a crit flag. mobk counts crits and crit damage per\ndamage type (a multi-hit critical counts all its hits; a missed critical is\nonly a miss). The ct table gains a Crits and a Crit Dam (with share of the\nrow's damage) column per type and in the total row; the default line length\ngrows from 72 to 102. Entries without the fields show 0.\n\nAddresses #286\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T20:39:46Z",
          "tree_id": "d290ad880001af015a2960730882fc7d8e5d9dc4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/d0632cd9f8a3f7a93ac38c74c2a134dc90b25f98"
        },
        "date": 1796416822989,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4115561.027251952,
            "unit": "iter/sec",
            "range": "stddev: 2.463630453687591e-8",
            "extra": "mean: 242.9802385089941 nsec\nrounds: 46623"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 208003.5113464294,
            "unit": "iter/sec",
            "range": "stddev: 7.733252507056677e-7",
            "extra": "mean: 4.807611148133466 usec\nrounds: 120020"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "77317934a51176467624b8fdb18abcae839d8659",
          "message": "fix: keep the noexp state across disconnects so a campaign turns experience back on (merges PR #292, addresses #291)\n\nA disconnect and a restart reset the noexp state to unknown and cleared\nbyauto, so a campaign start after a restart sent nothing and experience\nstayed off. Aardwolf keeps noexp on the character across logins, so the\nplugin now keeps its saved state and byauto. A disconnect clears only\nthe pending flag, so a reply lost with the link does not block the next\nsend. MUD lines still correct the state.\n\nAddresses #291\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-04T20:51:11Z",
          "tree_id": "25863ad05328ea405c3d86a1b8617f1167a35078",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/77317934a51176467624b8fdb18abcae839d8659"
        },
        "date": 1796417509396,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2984977.9679060318,
            "unit": "iter/sec",
            "range": "stddev: 9.497170751824179e-8",
            "extra": "mean: 335.0108479030088 nsec\nrounds: 189790"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 169688.22662743967,
            "unit": "iter/sec",
            "range": "stddev: 8.20229448702535e-7",
            "extra": "mean: 5.893160768280985 usec\nrounds: 178891"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8cb0b7423621be252dcca46ca7f43cb943770a79",
          "message": "fix: do not report exit changes of a maze room as a map mismatch (merges PR #295, addresses #294)\n\nStore a room whose GMCP details contain \"maze\" with the ignoreexits flag, so\nthe core mapper neither compares nor holds its exits. Name, terrain and area\ndifferences are still reported.\n\nAddresses #294\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T12:28:40Z",
          "tree_id": "75e4dd53047e2c4778f4b6a433aac1a50f24097d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/8cb0b7423621be252dcca46ca7f43cb943770a79"
        },
        "date": 1796473753191,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2988186.05970672,
            "unit": "iter/sec",
            "range": "stddev: 7.136687989097566e-8",
            "extra": "mean: 334.6511830318044 nsec\nrounds: 196117"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 164883.2542038818,
            "unit": "iter/sec",
            "range": "stddev: 9.666943600443247e-7",
            "extra": "mean: 6.0648972803719525 usec\nrounds: 171204"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9de0e2b7786c3920c39fec15787f0df73b5ab1c8",
          "message": "feat: move the campaign window's noexp controls into its menu and show NOEXP in its title bar (merges PR #296, addresses #293)\n\nfeat: move the campaign window's noexp controls into its menu and title badge\n\nThe noexp lines leave the footer. With the noexp plugin loaded the window\nmenu gets a checked \"Auto noexp\" item that toggles the auto setting and a\ndisplay-only \"Noexp is on/off\" item, and a red NOEXP badge shows in the\ntitle bar while noexp is on. Without the plugin the view is unchanged.\n\nUpdates uv.lock so bastproxy is at 9c6a3980 (core view badge and\ndisplay-only menu items).\n\nAddresses #293\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T12:53:02Z",
          "tree_id": "584dcd802519ae82e7e31d699c2018c37466fc72",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9de0e2b7786c3920c39fec15787f0df73b5ab1c8"
        },
        "date": 1796475226017,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5043071.640513054,
            "unit": "iter/sec",
            "range": "stddev: 1.4041479583464976e-8",
            "extra": "mean: 198.29184895304513 nsec\nrounds: 52116"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 259117.95776369006,
            "unit": "iter/sec",
            "range": "stddev: 4.7383713770649997e-7",
            "extra": "mean: 3.8592462237294187 usec\nrounds: 137704"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "974f4fee959957afe7619227b806b3e883c2f13d",
          "message": "feat: search statdb mobkills by name and link rooms to the mapper (merges PR #297, addresses #287, #288)\n\n* feat: search statdb mobkills by mob name\n\nAdd an optional name argument to #bp.aardwolf.statdb.mobkills. With a\nname, only kills whose mob name contains it are listed, ignoring case,\nnewest first, limited by -c. The match runs in SQL with a bound\nparameter and the %, _ and escape characters in the name escaped, so\nthey match literally. A search with no match prints \"No kills of\n<name>\", and the table title names the search.\n\nAddresses #287\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add an exact-name search and mapper links to statdb mobkills\n\nmobkills <name> -e (--exact) matches the whole mob name, ignoring case,\nwith a bound parameter. Without -e the substring search is unchanged;\n-e without a name is ignored.\n\nWhen the mapper plugin is loaded, a trailing Go column shows (w) and (g)\nfor each kill with a real room number (not empty, 0 or -1). In a web\nclient they are links that run client.mapper.walkto and\nclient.mapper.goto with the room. Other clients see the same aligned\ntext. Without the mapper the table is unchanged.\n\nAddresses #287\nAddresses #288\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: keep the statdb report module free of bastproxy imports\n\nThe mobkill links imported bastproxy.libs.outputlink at the top of\nlibs/_report.py, which needs BASTPROXY_HOME at import time and broke the\ntest suite without it. The plugin now passes OutputLink and link_line in\nthrough Formatters, like the other core helpers.\n\nAddresses #287\nAddresses #288\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: show only name, level and room in statdb mobkills by default\n\nThe mobkills table now lists Name, Lvl, Room and, when the mapper is\nloaded, the (w) (g) links. -d (--details) shows every column as before.\n-d combines with a name, -e and -c.\n\nAddresses #287\nAddresses #288\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T14:09:06Z",
          "tree_id": "ea6a3ace6a30f58cc961bd03dae78438388d71ef",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/974f4fee959957afe7619227b806b3e883c2f13d"
        },
        "date": 1796479778172,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3167934.3122498128,
            "unit": "iter/sec",
            "range": "stddev: 3.9778913984331393e-8",
            "extra": "mean: 315.6631108584499 nsec\nrounds: 191242"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163558.09336116427,
            "unit": "iter/sec",
            "range": "stddev: 9.52549499529917e-7",
            "extra": "mean: 6.1140355665055885 usec\nrounds: 169148"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ddd363bfbdfe7c86e01ed85c3c4eb23ff5769070",
          "message": "feat: add a Go column with walk and goto links to the mapper's room lists (merges PR #300, addresses #299)\n\nThe shops, train, quest, notes, cexits and portals lists now end with a\nGo column whose (w) and (g) links run client.mapper.walkto and\nclient.mapper.goto for the row's room. Searches link the room found,\ncexits the source room, and portals the destination (the walk reaches\nit through the portal). Rows without a real room get no links, and a\nTelnet client sees the same aligned text. The column is added only when\nthe core mapper is loaded.\n\nThe Go column code from the statdb mobkills table moves to\naardwolf/_libs/golinks.py, which imports nothing from bastproxy; the\nlink helpers are passed in.\n\nAddresses #299\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T15:27:07Z",
          "tree_id": "3d2dfd9fac624d802b91935093dab344dbfca585",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ddd363bfbdfe7c86e01ed85c3c4eb23ff5769070"
        },
        "date": 1796484463933,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3046565.5792517737,
            "unit": "iter/sec",
            "range": "stddev: 5.157384540512751e-8",
            "extra": "mean: 328.23846196200924 nsec\nrounds: 197239"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 164752.38546262524,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013982126300097158",
            "extra": "mean: 6.0697148462645725 usec\nrounds: 170329"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "487c2a219ba160b8d5d456d18edcda895e1cb805",
          "message": "chore: bump filelock to 4.3.3 to clear pip-audit findings (merges PR #303, addresses #302)\n\nThe locked filelock 4.2.4 has known vulnerabilities fixed in 4.3.0, so\ndoit audit failed on every branch. filelock is a dev-only transitive\ndependency (pre-commit/virtualenv, pip-audit); uv.lock is the only change.\n\nAddresses #302\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T21:26:17Z",
          "tree_id": "ba17f187926ef6b7f31630a58ffe914e3cf6e2ce",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/487c2a219ba160b8d5d456d18edcda895e1cb805"
        },
        "date": 1796506015580,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3939255.1393809184,
            "unit": "iter/sec",
            "range": "stddev: 2.995851831446301e-8",
            "extra": "mean: 253.8550981384661 nsec\nrounds: 190549"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 214222.79425794396,
            "unit": "iter/sec",
            "range": "stddev: 4.805607412124533e-7",
            "extra": "mean: 4.668037327511973 usec\nrounds: 111446"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "76e35c8de9ca32bcfab71cc42be6cc9a507b5189",
          "message": "chore: give the aardwolf package a URL for the About dialog (merges PR #301, addresses #298)\n\n* chore: give the aardwolf package a URL for the About dialog\n\nSet __url__ in the aardwolf package and export it, so the web client's\nAbout dialog links the repository as \"aardwolf home page\". __title__\nstays unset, so the row keeps its default title. A test checks the URL\nis an https link, and is added to the mutmut test selection.\n\nAddresses #298\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* chore: title the aardwolf package \"Aardwolf Plugins\" in the About dialog\n\nSet __title__ so the About row reads \"Aardwolf Plugins\" and its link\n\"Aardwolf Plugins home page\". The package metadata test now asserts the\ntitle.\n\nAddresses #298\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T21:33:45Z",
          "tree_id": "853a1d20ab2ff33937f231c4cc20131e42a4c093",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/76e35c8de9ca32bcfab71cc42be6cc9a507b5189"
        },
        "date": 1796506459918,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3772194.8145480673,
            "unit": "iter/sec",
            "range": "stddev: 3.063869860467322e-8",
            "extra": "mean: 265.097655121984 nsec\nrounds: 193912"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 213622.30391470264,
            "unit": "iter/sec",
            "range": "stddev: 6.689998523202738e-7",
            "extra": "mean: 4.681159137761619 usec\nrounds: 111570"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "15295313485b00b4a3c6d2af3bc9791d6f7680f2",
          "message": "fix: load the aardwolf package when its generated _version.py is missing (merges PR #305, addresses #304)\n\n_version.py is generated by hatch-vcs and gitignored, so a plain source\ncheckout has none and importing aardwolf failed. Fall back to the\ninstalled distribution's version from importlib.metadata, and to\n\"0+unknown\" when the distribution is not installed.\n\nAddresses #304\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-05T22:51:47Z",
          "tree_id": "90fe78fb8b50f5c327159d0045eb6f8e8ae555f2",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/15295313485b00b4a3c6d2af3bc9791d6f7680f2"
        },
        "date": 1796511146407,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3912945.7261072686,
            "unit": "iter/sec",
            "range": "stddev: 3.3904095774891116e-8",
            "extra": "mean: 255.56193977544228 nsec\nrounds: 193125"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 200302.99643015765,
            "unit": "iter/sec",
            "range": "stddev: 0.000001326452723944205",
            "extra": "mean: 4.992436547741229 usec\nrounds: 111446"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "effd03311347ec05a08af51fec76a35c6d9de61d",
          "message": "chore: synchronize with pyproject-template cff4fcb (merges PR #309, addresses #308)\n\nSyncs the following template improvements (c414996 -> cff4fcb):\n- endavis/pyproject-template#1372 (rename doit tasks to <target>_<action>, ADR-9033;\n  old names such as `doit check`, `doit issue`, `doit pr` are removed)\n- endavis/pyproject-template#1353 (keep one issue listing mutants that survive the weekly mutation run)\n- endavis/pyproject-template#1359 (cover StructuredFileFormatter extra_fields)\n- endavis/pyproject-template#1360 (type-check shipped tests where tests/ is a package)\n- endavis/pyproject-template#1364 (distinct dependabot catch-all group names)\n- endavis/pyproject-template#1366 (dev dependency minor/patch bumps)\n- endavis/pyproject-template#1368, #1371 (Actions event policy doc and `doit repo_actions_policy`)\n- endavis/pyproject-template#1365 (setup-uv 10.4.2)\n- endavis/pyproject-template#1374 (doc fixes for nonexistent doit tasks)\n\nLocally customized files were 3-way merged; README.md and docs/usage/basics.md\nkeep their project content with the task renames applied. A stale `doit test` in\ndocs/development/ci-cd-testing.md, caught by the new test_doc_doit_commands.py,\nis renamed too. The sync point is recorded in .config/pyproject_template/settings.toml.\n\nAddresses #308\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sc4dWH9F3AdxMxnkn2\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-07T15:41:14Z",
          "tree_id": "e756ddb8422584c0d7033d246f82828337708014",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/effd03311347ec05a08af51fec76a35c6d9de61d"
        },
        "date": 1796658115690,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2917662.6967361346,
            "unit": "iter/sec",
            "range": "stddev: 9.15970292661246e-8",
            "extra": "mean: 342.7400984763103 nsec\nrounds: 194970"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163408.02957096597,
            "unit": "iter/sec",
            "range": "stddev: 9.072600168066124e-7",
            "extra": "mean: 6.119650317218426 usec\nrounds: 169751"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5aa1e793fcddea584b54059205aa8c64e337f072",
          "message": "fix: re-wield the second weapon after the mapper holds a portal (merges PR #312, addresses #310)\n\n* fix: re-wield the second weapon after the mapper holds a portal\n\nA character without the portal wear slot holds the portal, which takes the\noff hand and removes the second weapon or shield. The mapper recorded only\nthe portal and hold slots, so the second weapon stayed in inventory.\n\nRecord the portal, hold, second and shield slots before wearing the portal.\nAfter the portal is put away, wear back the held item, then the second\nweapon and shield that the hold cleared. A portal in the portal slot still\nrestores only that slot.\n\nAddresses #310\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: restore the portal gear before the walk moves on\n\n_walk_portal sent enter and the rest of the walk was sent at once, so the\nmove commands reached the MUD before the put and wear commands that\n_restore_portal sends when the portal's room arrives. The gear came back\nonly after the whole run.\n\nHold the rest of the walk after a portal step, at the head of the plan and\nmid-walk. Send it once the room has arrived and the portal is restored. A\nwalk failure or cancel drops the held part.\n\nAddresses #310\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-08T11:32:42Z",
          "tree_id": "1e818df8d1766638a8003b69a4c3c2ed7878ff2d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/5aa1e793fcddea584b54059205aa8c64e337f072"
        },
        "date": 1796729600882,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3622518.36061719,
            "unit": "iter/sec",
            "range": "stddev: 6.088320810537455e-8",
            "extra": "mean: 276.05105080257596 nsec\nrounds: 192234"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 194250.98366474142,
            "unit": "iter/sec",
            "range": "stddev: 7.85113807680118e-7",
            "extra": "mean: 5.147979079096476 usec\nrounds: 104680"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5557ac12c4de463481e24f64e4caa033caf13def",
          "message": "feat: add a portal command that uses a portal item by name, with a port alias (merges PR #313, addresses #311)\n\nMove the mapper's take, wear, enter and restore steps for a portal item\ninto the eq plugin as the portal.use and portal.restore APIs, backed by\na pure PortalSwap class in the eq libs. The mapper calls them through\nthe API and keeps its own restore points, so a walk behaves as before.\n\nAdd #bp.aardwolf.eq.portal <keywords|serial>: it finds a carried item of\ntype portal by whole words of its name, uses it, and restores the gear\nwhen the next GMCP room.info with a new room arrives, or after 5 seconds.\nAdd a built-in port alias through the aliases plugin when it is loaded;\na user's own port alias is never replaced.\n\nAddresses #311\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-08T12:11:54Z",
          "tree_id": "e8b55f0fcf4f3f4ac0074f349c37716279e56331",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/5557ac12c4de463481e24f64e4caa033caf13def"
        },
        "date": 1796731945393,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2991908.5501661515,
            "unit": "iter/sec",
            "range": "stddev: 4.9672592558806826e-8",
            "extra": "mean: 334.23481474541273 nsec\nrounds: 190913"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 156394.8394508371,
            "unit": "iter/sec",
            "range": "stddev: 0.0000019837222605326885",
            "extra": "mean: 6.394072870379786 usec\nrounds: 171263"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "029acd625bf9f5bdcbdf36e675ba7dcc8d849158",
          "message": "feat: publish quest and room values for action conditions (merges PR #315, addresses #314)\n\n* feat: publish quest and room values for action conditions\n\nThe quest plugin publishes aardwolf.quest.state (none, active, completed),\naardwolf.quest.target_room and aardwolf.quest.in_target_room. The mapper\npublishes aardwolf.mapper.room.uid and the room flags as booleans\n(is_shop, is_bank, is_healer, is_trainer, is_questor, is_pk, is_graffiti,\nis_maze, is_noportal, is_norecall) through core's state API, so an action\ncan read them with a state: condition. Each plugin sets a value only when\nit changes. The quest target room is resolved by area and room name and is\npublished only when exactly one room matches; in_target_room falls back to\na name comparison. Mapper values are removed on disconnect, and core\nremoves all values on unload.\n\nBumps the bastproxy entry in uv.lock to core bfbc103d, which adds\nlibs/state.py (owner-approved). The a102 unload tests stub the new core\nstate.value.remove.for.owner call that the base plugin now makes.\n\nAddresses #314\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add a killed state to the published quest state\n\naardwolf.quest.state is now none, active, killed or completed. It becomes\nkilled when the target is killed (the GMCP killed action, or a status\nmessage that reports the target dead) and stays killed through later\nstatus messages of the same quest, until comp (completed), fail, timeout\n(none) or a new start (active). target_room and in_target_room treat\nkilled like active and completed. The documented action now waits for\nstate=killed and aardwolf.mapper.room.is_questor=true, then sends\nquest complete.\n\nAddresses #314\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-08T15:41:44Z",
          "tree_id": "28aea5a815bd458142ce8b6e910a522806fc81ed",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/029acd625bf9f5bdcbdf36e675ba7dcc8d849158"
        },
        "date": 1796744551123,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5042958.005027162,
            "unit": "iter/sec",
            "range": "stddev: 1.5257830301305325e-8",
            "extra": "mean: 198.29631716209659 nsec\nrounds: 52541"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 262221.46129133616,
            "unit": "iter/sec",
            "range": "stddev: 5.257210198530237e-7",
            "extra": "mean: 3.8135703884624803 usec\nrounds: 139959"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "703d407d7bac7653afff82a0d73d93545b5ebe1e",
          "message": "feat: remember doors and warded doors so goto opens every door on its path (merges PR #317, addresses #316)\n\n* feat: remember doors and warded doors so goto opens every door on its path\n\nLearn doors from closed-exit tags and door-closed lines, and warded doors\nfrom the wards bounce, including while a goto run is stopped. The flags are\nstored as door and warded keys in the exit requirement, kept by lockexit\nand never removed automatically. The pre-step opens every known door on a\npath, and under pass door only the warded ones. A new doors command lists\nthe known doors of a room.\n\nAddresses #316\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: learn a closed-exits line only on a room whose exits it matches\n\nThe exits line and the room's GMCP info may arrive in either order, so a\nclosed set could be flagged on the wrong room. A line now counts for a room\nonly when the full set of plain directions it lists equals the room's stored\nplain exits, and not when the previous room fits it equally. A mismatch\nlearns nothing and logs why, so a wrong order leaves a door unlearned\ninstead of learned on the wrong room.\n\nAddresses #316\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-08T22:01:06Z",
          "tree_id": "69f67540eabda097ed7cf9b7cd5ad60d27556e1f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/703d407d7bac7653afff82a0d73d93545b5ebe1e"
        },
        "date": 1796767299761,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5932737.581097866,
            "unit": "iter/sec",
            "range": "stddev: 1.722119488867681e-8",
            "extra": "mean: 168.5562501847499 nsec\nrounds: 60883"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 282630.55267444224,
            "unit": "iter/sec",
            "range": "stddev: 5.12163781783466e-7",
            "extra": "mean: 3.538187894186672 usec\nrounds: 150151"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f22fcee33d4188367e38ec495a08fd8b5572ea6e",
          "message": "feat: report carried portal items and where a used portal led, as eq events (merges PR #320, addresses #318)\n\nAdd the portal.list.carried API, which returns the carried portal items\n(vault and keyring excluded), and the portals_carried_changed event, raised\nwith the full list only when the carried set really changes. Add the\nportal_used event, raised on the room change after any portal.use with the\nserial, name, from-room and to-room uids; nothing is raised on a timeout or\na refusal.\n\nAddresses #318\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T13:21:34Z",
          "tree_id": "820391054a4afd6670021c6e135519b7fdedfe3e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f22fcee33d4188367e38ec495a08fd8b5572ea6e"
        },
        "date": 1796822535752,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5529072.628555693,
            "unit": "iter/sec",
            "range": "stddev: 4.88697659969249e-8",
            "extra": "mean: 180.8621566725957 nsec\nrounds: 57751"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 257914.1534074964,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011732965005196616",
            "extra": "mean: 3.8772591065215054 usec\nrounds: 140037"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "52d908fd3bea57f64a55d9d7b9ae6741bf8b60ab",
          "message": "feat: learn portal destinations by item name and keep portal exits in step with carried portals (merges PR #321, addresses #319)\n\nThe mapper records where each portal item leads, keyed by the item name,\nfrom eq's portal-used event, and keeps one eqportal:<serial> exit per\ncarried portal whose name is known. Exits sync on eq's\ncarried-portals-changed event and once at load, so a re-bought portal\nwith a new serial works at once and a lost one loses its exit. The\nrequirement check allows a portal exit only while eq carries the item;\nthe vault and keyring do not count. Existing eqportal exits migrate to\nname records once, when eq knows the item.\n\nBREAKING CHANGE: the mapper portal command no longer takes an item\nserial. Use #bp.aardwolf.eq.portal to use a portal item, which teaches\nthe map where it leads.\n\nAddresses #319\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T13:56:48Z",
          "tree_id": "f63acd9f3258a657e206ea35f17c09ab51ba8ccb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/52d908fd3bea57f64a55d9d7b9ae6741bf8b60ab"
        },
        "date": 1796824657785,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5119961.968185617,
            "unit": "iter/sec",
            "range": "stddev: 1.4216768872515678e-8",
            "extra": "mean: 195.3139508093601 nsec\nrounds: 53303"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 261830.91712939093,
            "unit": "iter/sec",
            "range": "stddev: 4.914611057839717e-7",
            "extra": "mean: 3.8192586687760124 usec\nrounds: 138716"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7b4fdb1a1997378d8bab3b889887b30b1c438cd7",
          "message": "feat: set up the character on first active: dtrack a skill and create a private group (merges PR #323, addresses #322)\n\nfeat: set up the character on first active with a dtrack skill and a private group\n\nAdd the setupchar plugin. When the character first becomes active it sends\n`dtrack skill <skill>` and `group create <Name>! private`, the name read from\nGMCP char.base.name. The `skill` setting defaults to backstab and an empty\nvalue skips dtrack; the `group` setting defaults to on, and an unknown name\nskips the group command.\n\nAddresses #322\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T14:56:12Z",
          "tree_id": "454be84ccd6bf4ac19e949112eaed6b85717e199",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/7b4fdb1a1997378d8bab3b889887b30b1c438cd7"
        },
        "date": 1796828218795,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2762984.1175205735,
            "unit": "iter/sec",
            "range": "stddev: 1.2471603711251172e-7",
            "extra": "mean: 361.9275238170289 nsec\nrounds: 192308"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 158476.05631060846,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010750133422782878",
            "extra": "mean: 6.310101495963712 usec\nrounds: 163908"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7d2dea2e2d91fae98496e1aa19c3b43a5c4fcb1e",
          "message": "feat: add read APIs for gq mobs left, mob kill rooms and the quest target (merges PR #325, addresses #324)\n\nAdd three read-only APIs that return copies, for the moblookup plugin:\n\n- plugins.aardwolf.gq:mobs.left.get() returns the mobs left, or [] off a\n  global quest.\n- plugins.aardwolf.statdb:mobkills.rooms.get(name, exact=False) returns\n  name, room_id and kills rows through a new StatStore.mobkill_rooms.\n  Kills with a room_id of 0 or below, or a non-numeric one, are left out.\n- plugins.aardwolf.quest:target.get() returns the state, mob, area, room\n  and room_uid of the current quest, or {} with no quest.\n\nEach is documented in its plugin's docs page.\n\nAddresses #324\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T15:47:20Z",
          "tree_id": "a00bd4527b06cede4370c5b6610b06e110e662b0",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/7d2dea2e2d91fae98496e1aa19c3b43a5c4fcb1e"
        },
        "date": 1796831275889,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3912863.555376812,
            "unit": "iter/sec",
            "range": "stddev: 3.1669470558432445e-8",
            "extra": "mean: 255.56730661509079 nsec\nrounds: 191645"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 215827.76825432392,
            "unit": "iter/sec",
            "range": "stddev: 6.86652037545728e-7",
            "extra": "mean: 4.633324099527521 usec\nrounds: 113857"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1103f72220d5942a19e6097d9cef4e0aef257b02",
          "message": "feat: learn area routes from Aardwolf's speedwalks, including steps that are not directions (merges PR #327, addresses #326)\n\n* feat: learn area routes from Aardwolf's speedwalks, including steps that are not directions\n\nCapture the speedwalks reply (typed, or sent by the new speedwalks -r\ncommand) into a persisted per-area store of routes and notes. Add the\nspeedwalk.get, speedwalk.run and speedwalk.goto APIs. speedwalk.run goes to\nAylor recall, then walks the route one command at a time, recording each\nnon-direction step that leads to a new room as a custom exit. A goto,\nwalkto or next with no path falls back to the area's route.\n\nAddresses #326\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: read the speedwalks by itself when none are stored\n\nQueue a hidden speedwalks read once per connection when the character\nfirst becomes active and no routes are stored. speedwalk.run, speedwalk.goto\nand the no-path fallback start the same read and tell the client to retry\nwhen the store is empty. A typed speedwalks or -r still shows the reply.\n\nAddresses #326\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T17:12:36Z",
          "tree_id": "009326d3b3185ae98728db960467341eb1fcb7b3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1103f72220d5942a19e6097d9cef4e0aef257b02"
        },
        "date": 1796836465904,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2997224.4733863184,
            "unit": "iter/sec",
            "range": "stddev: 4.9652130241801935e-8",
            "extra": "mean: 333.6420107601023 nsec\nrounds: 192753"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 159969.8929132266,
            "unit": "iter/sec",
            "range": "stddev: 9.106300425658106e-7",
            "extra": "mean: 6.251176279416752 usec\nrounds: 169549"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d441f37536815425c04206a2474eaab654d75fae",
          "message": "feat: learn custom exits from the movement commands the player types (merges PR #329, addresses #328)\n\nA non-direction command the client sent, followed by a room change with\nno other line sent to the MUD in between and within a window setting, is\na candidate custom exit. A candidate seen twice with the same result is\nadded as an exit; a second sighting in a different room discards it.\nAardwolf's own commands are ignored except a keep-list, both settings.\nMapper walking, other plugins' sends and eq portal use are never learned,\nand exits that already exist are never changed. cexitpending lists or\nclears the pending candidates.\n\nAddresses #328\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T18:12:52Z",
          "tree_id": "5295835efaef04ad7b3833d7410904b37ddadaa8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/d441f37536815425c04206a2474eaab654d75fae"
        },
        "date": 1796840007771,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4842406.030973846,
            "unit": "iter/sec",
            "range": "stddev: 2.2566030627103428e-8",
            "extra": "mean: 206.50891181029115 nsec\nrounds: 56764"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 254189.93323698489,
            "unit": "iter/sec",
            "range": "stddev: 8.140498243516146e-7",
            "extra": "mean: 3.93406610271889 usec\nrounds: 148655"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "7087dbb17458e17dddac35900a2a041998d3b914",
          "message": "docs: state the measured GA/EOR result in the custom exit learning limitation (merges PR #331, addresses #330)\n\nThe limitation said the proxy had no prompt information and that GA/EOR\nwith noprompt was unverified. The core does flag lines followed by GA or\nEOR (is_prompt); with noprompt on, no Aardwolf reply line was flagged\n(measured in #328), so learning keeps the time window.\n\nAddresses #330\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T18:38:07Z",
          "tree_id": "e62c587805dd9b035c4d529143ee1110842f3674",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/7087dbb17458e17dddac35900a2a041998d3b914"
        },
        "date": 1796841528302,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4895793.7251511,
            "unit": "iter/sec",
            "range": "stddev: 2.163433185142691e-8",
            "extra": "mean: 204.25697162499156 nsec\nrounds: 50925"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 258387.30615969852,
            "unit": "iter/sec",
            "range": "stddev: 5.699744483987872e-7",
            "extra": "mean: 3.87015916092233 usec\nrounds: 138294"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b803a46f0d89e7b109a88da15b05d88262f608ac",
          "message": "feat: unlearn a learned custom exit that lands somewhere else (merges PR #333, addresses #332)\n\nRecord which custom exits the learner added. When the player takes a\nlearned exit with a typed command (same rules as learning) and lands in\na room other than the stored destination, remove the exit and remember\nthe (from room, command) pair as unreliable so it is never learned\nagain. Hand-added, hand-replaced and previously learned exits are never\nremoved. List the unreliable pairs with `cexitpending -u` and clear them\nwith `cexitpending -u -c`.\n\nAddresses #332\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-09T21:48:52Z",
          "tree_id": "990cd26b729d63a7cab1cf9d19f7280dd3bc524d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/b803a46f0d89e7b109a88da15b05d88262f608ac"
        },
        "date": 1796852966740,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5108090.36267155,
            "unit": "iter/sec",
            "range": "stddev: 1.5941476010764098e-8",
            "extra": "mean: 195.76787585977556 nsec\nrounds: 53311"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 258198.79640917358,
            "unit": "iter/sec",
            "range": "stddev: 5.29064575656113e-7",
            "extra": "mean: 3.8729847462777367 usec\nrounds: 137704"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "045a2c2eeb80bcf581f00b66e65dcf60acb768be",
          "message": "chore: add a port-plugin skill and a porting-parity rule (merges PR #338, addresses #334)\n\nPorts of original plugins drifted from the originals and the drift was\nonly found at a live check (bastproxy-bastaard#13, #16). Add the\nport-plugin skill (read the original, parity table, ask-first\ndifferences, one test per branch, independent parity review) and a short\nporting-parity rule, mirrored across the Claude, Copilot and\nCodex/Antigravity surfaces, with a test and doc updates.\n\nThe skill is hand-mirrored to .claude/skills rather than added to\nSHARED_SKILLS, whose count is pinned by existing tests.\n\nAddresses #334\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T10:15:51Z",
          "tree_id": "73d3c4bd0de40a366ab29be2889f5841963f5420",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/045a2c2eeb80bcf581f00b66e65dcf60acb768be"
        },
        "date": 1796897783998,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5823836.19036665,
            "unit": "iter/sec",
            "range": "stddev: 1.4118141415282474e-8",
            "extra": "mean: 171.70812627836693 nsec\nrounds: 59155"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 272595.14301781193,
            "unit": "iter/sec",
            "range": "stddev: 0.000002211889159885694",
            "extra": "mean: 3.6684439382496916 usec\nrounds: 149701"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b05e21875a4c0a0d07bab308e624d835bfd362ca",
          "message": "fix: stop hiding unrelated lines after aflags, itemid and mapper replies (merges PR #339, addresses #336)\n\n* chore: refresh the bastproxy core lock for hide_close_on_text\n\nMove the locked core from bfbc103d to 886fc1fa so the venv's mudcmds\nhas the opt-in type.add hide_close_on_text option.\n\nAddresses #336\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: close the hide window at the first text line for plugins that finish on their reply's last line\n\nOpt aflags, itemid (invdetails and identify) and the mapper areas and\nspeedwalks reads into the core hide_close_on_text option, so a line that\narrives after the reply is shown instead of hidden to the prompt. cp,\nwhois and itemkeep finish before the reply's last line and are left as\nthey were, with a comment saying why. Reply parsing is unchanged.\n\nAddresses #336\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T10:41:54Z",
          "tree_id": "d01f07db79f860c4c1b27fbf6991d71181a46e6f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/b05e21875a4c0a0d07bab308e624d835bfd362ca"
        },
        "date": 1796899351777,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3950810.883034867,
            "unit": "iter/sec",
            "range": "stddev: 3.63018189147408e-8",
            "extra": "mean: 253.1125962758908 nsec\nrounds: 191278"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 209335.94781599156,
            "unit": "iter/sec",
            "range": "stddev: 0.0000013448428382970125",
            "extra": "mean: 4.777010400903577 usec\nrounds: 110327"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0574138abb7452b0806f1858ac6fa888d6882f7f",
          "message": "fix: run statdb and eqdb backups on an anchored schedule that survives restarts (merges PR #341, addresses #340)\n\nfix: run statdb and eqdb backups on schedule after a restart\n\nReplace each plugin's two-timer chain (a one-time backup_start timer that\nadded the interval timer when it fired) with one anchored timer:\ntimer.add(name, backup, backupinterval, time=backupstart, catchup=True).\nA restart now schedules the next slot of the day, and downtime over a slot\ngives one catch-up backup. An interval of 0 or 24h or more backs up once a\nday at backupstart. Refresh the bastproxy lock to e0a7a803 for the core\nanchored-schedule support.\n\nAddresses #340\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T11:58:57Z",
          "tree_id": "24a6513f6c1d4295a1c84dec6388afcc4de77f76",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/0574138abb7452b0806f1858ac6fa888d6882f7f"
        },
        "date": 1796903977631,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3934284.9399621333,
            "unit": "iter/sec",
            "range": "stddev: 3.316388613891859e-8",
            "extra": "mean: 254.1757943972469 nsec\nrounds: 192013"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 206622.5456078535,
            "unit": "iter/sec",
            "range": "stddev: 7.68075662928746e-7",
            "extra": "mean: 4.839742909265517 usec\nrounds: 110461"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0c616d12764e51d9a7c28a6a0e6f1ab8b1555e77",
          "message": "fix: stop hiding unrelated lines after whois and itemkeep replies (merges PR #343, addresses #336)\n\nfix: finish whois and itemkeep hidden replies where they end\n\nThe whois and itemkeep queued commands hid every line up to the prompt,\nso an unrelated line arriving after the reply was hidden too.\n\nwhois now finishes on the warinfo hint, the last line of its reply, or\nat the prompt when the hint is missing. itemkeep finishes a one-line\nreply on its own line and a \"Keep status added\" reply on its {invitem}\nline, or at the prompt. Both types set hide_close_on_text, so the first\ntext line after the reply is shown.\n\ncp check and cp info stay as they are: the lines after their finishing\nline vary in presence and order and have not been captured, so the\nreply has no reliable end. The comments and docs say why.\n\nAddresses #336\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T12:43:10Z",
          "tree_id": "f5e93e084bd1922df5129328e703c03423a0f8c5",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/0c616d12764e51d9a7c28a6a0e6f1ab8b1555e77"
        },
        "date": 1796906625244,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3898512.6019830885,
            "unit": "iter/sec",
            "range": "stddev: 3.633641835797967e-8",
            "extra": "mean: 256.50808451698265 nsec\nrounds: 198138"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 205381.0629451906,
            "unit": "iter/sec",
            "range": "stddev: 9.250484392763998e-7",
            "extra": "mean: 4.868998074407994 usec\nrounds: 110096"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f91b727ac4c3dfa8599b0903d3bc2bdb8ac5b6e0",
          "message": "feat: add a statdb API that summarizes a mob's kills with levels and XP (merges PR #344, addresses #335)\n\n* feat: add a statdb API that summarizes a mob's kills with levels and XP\n\nAdd mobkills.summary.get(name, exact=False), a read-only API beside\nmobkills.rooms.get. It returns one entry per matched mob with every kill\n(including kills with no room), the distinct level % 201 values, the\ncount and total XP of kills with non-zero xp, and the real rooms by kills.\n\nAddresses #335\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: sum the xp column for the mob summary total_xp\n\nThe original MUSHclient moblookup adds the xp of each kill whose xp is\nnot 0 and averages it over those kills, so mobkills.summary.get now sums\nxp, not totalxp. The tests use data where the two columns differ.\n\nAddresses #335\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T13:33:08Z",
          "tree_id": "394575ee7ba45b70bf32309ea04ed59486ad361b",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f91b727ac4c3dfa8599b0903d3bc2bdb8ac5b6e0"
        },
        "date": 1796909620972,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5600071.777621458,
            "unit": "iter/sec",
            "range": "stddev: 1.938703767119536e-8",
            "extra": "mean: 178.5691397735502 nsec\nrounds: 56799"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 279491.16466421605,
            "unit": "iter/sec",
            "range": "stddev: 5.671638042740784e-7",
            "extra": "mean: 3.5779306340556833 usec\nrounds: 145965"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ce2d6afab2eb7cbc0d9cd6b1e7ceade60a4d0637",
          "message": "fix: keep two rows for the room name in the Map window so it never scrolls (merges PR #346, addresses #345)\n\nfix: keep two rows for the room name in the Map window\n\nbuild_map_view now always passes a header with header_rows=2, so the\nband above the map keeps its height with a short, long, empty or missing\nroom name and the map no longer gets a scroll bar from the name. A name\nwithout text sends an empty header list. Refreshes the bastproxy lock to\nadb681b6, which has the header_rows view field, and lets vulture ignore\nthe protocol keyword.\n\nAddresses #345\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T16:18:00Z",
          "tree_id": "e2177774a4726c6db2591375f4fb2b6b67b47926",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ce2d6afab2eb7cbc0d9cd6b1e7ceade60a4d0637"
        },
        "date": 1796919520501,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3556232.1331774965,
            "unit": "iter/sec",
            "range": "stddev: 3.920251893797727e-8",
            "extra": "mean: 281.19649183488457 nsec\nrounds: 196696"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 184765.42506212712,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012797304461697828",
            "extra": "mean: 5.4122680131510075 usec\nrounds: 101523"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a5aaf006928f3f5abfc4b6f3ef214dcd8c521b9a",
          "message": "fix: stop hiding unrelated lines after cp campaign check and info replies (merges PR #349, addresses #342)\n\nfix: finish cp campaign check and info at the reply's last line\n\nThe queued campaign check and info types finished early and hid every\nline up to the prompt, so unrelated MUD lines in between were hidden.\nFinish each reply on its last text line (the status line after the count\nor time-left line, or the \"Use 'cp check'\" line) and set\nhide_close_on_text=True. The prompt stays as the fallback. The count\nline now also matches the singular \"campaign\".\n\nAddresses #342\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T18:03:20Z",
          "tree_id": "b1b74e9b8e40712c91686a9110e36176428ce4c8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a5aaf006928f3f5abfc4b6f3ef214dcd8c521b9a"
        },
        "date": 1796925833266,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6165669.586404695,
            "unit": "iter/sec",
            "range": "stddev: 1.1215303570372864e-8",
            "extra": "mean: 162.1883861900418 nsec\nrounds: 63316"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 300702.1944825654,
            "unit": "iter/sec",
            "range": "stddev: 5.214143124090244e-7",
            "extra": "mean: 3.3255493918850654 usec\nrounds: 154823"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "66d629c22d59f5775662cd251a965580b2c634f7",
          "message": "fix: keep the whole walk after an item portal when the path also has a door (merges PR #350, addresses #347)\n\nA goto whose path took an item portal and later a door lost the leg\nbetween them. The door split the path into runs, and the second run's\nmovement call dropped the held walk and sent at once.\n\nAfter an item portal, the pre-step callback now defers later door\ncommands of the same walk_id and returns [], so the run is not split and\nthe movement callback holds the whole tail, doors included, until the\nlanding room arrives. A movement call with the held walk's walk_id is\nappended in order instead of bumping the send token. A different walk_id\nis a new walk and cancels what is held. Uses core's walk_id (bastproxy\n#1040); uv.lock refreshed to core 28658324.\n\nAddresses #347\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T18:55:28Z",
          "tree_id": "219b0d6d9c63f73dd858c218feab5ae757adab98",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/66d629c22d59f5775662cd251a965580b2c634f7"
        },
        "date": 1796928964744,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4398734.300401481,
            "unit": "iter/sec",
            "range": "stddev: 2.1006530266514907e-8",
            "extra": "mean: 227.33812312981217 nsec\nrounds: 46439"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 221410.59710585774,
            "unit": "iter/sec",
            "range": "stddev: 0.000001077065584947047",
            "extra": "mean: 4.516495655905278 usec\nrounds: 122235"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "df04b50004f631f9fefe784360d6912b3b894bad",
          "message": "fix: restore portal gear even when eq has not yet seen the swap (merges PR #351, addresses #348)\n\nfix: restore portal gear when eq has not yet seen the swap\n\nWhen the restore ran before eq recorded the slot the portal took,\nPortalSwap.restore sent a bare put and wore nothing back. It now takes\nthe portal as held: it sends remove, then put, then wears the noted\nhold, second and shield items back. The normal path is unchanged.\n\nAddresses #348\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T19:02:23Z",
          "tree_id": "f2fbf758577a06c77f3b5bfd0f11c6998474b2b9",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/df04b50004f631f9fefe784360d6912b3b894bad"
        },
        "date": 1796929375622,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5255892.137584163,
            "unit": "iter/sec",
            "range": "stddev: 2.8256337815401815e-8",
            "extra": "mean: 190.26265642879872 nsec\nrounds: 54178"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 274657.597195316,
            "unit": "iter/sec",
            "range": "stddev: 7.027586349754613e-7",
            "extra": "mean: 3.640896921154067 usec\nrounds: 143885"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "68ec6c96ae1a32f476d0113ef2d5a0ba966d3e97",
          "message": "feat: record what each daily blessing gives and what remains (merges PR #352, addresses #134)\n\nfeat: record each daily blessing and what remains of it\n\nThe daily plugin now reads the blessing table after the receive line and\nthe `daily` reply, the one-time `Ayla blesses you with ...` rewards, and\nthe \"remaining\" lines. It raises ev_plugins.aardwolf.daily_received with\nthe rows and rewards, and a new blessings command shows what is active\nand what remains. Unknown rows are kept as text. The BLESSING_WAIT\ncomment now says the 23 hour wait is verified.\n\nstatdb listens for the event through the event API and stores each\nblessing in the new blessings and blessingitems tables (schema version\n18, added by a migration that is safe on an existing database). Two web\ntable pages list them. Docs describe the event, the command and the\ntables.\n\nAddresses #134\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T19:39:59Z",
          "tree_id": "d82a20b7dc32a017759209e64e407d84d80a6bc4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/68ec6c96ae1a32f476d0113ef2d5a0ba966d3e97"
        },
        "date": 1796931640617,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5108383.077335321,
            "unit": "iter/sec",
            "range": "stddev: 1.4789913403588846e-8",
            "extra": "mean: 195.7566581951854 nsec\nrounds: 53121"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 259962.36847437068,
            "unit": "iter/sec",
            "range": "stddev: 5.159102087048234e-7",
            "extra": "mean: 3.8467106061106247 usec\nrounds: 138524"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1a8c212734160c4c27fd2fc9174d0d12fbb97159",
          "message": "feat: show quest, campaign and global quest in one Events window (merges PR #354, addresses #353)\n\n* feat: show quests, campaigns and global quests in one tabbed Events window\n\nA new events plugin owns one web window with Quest, CP and GQ tabs, as the\nbastmush miniwin_events plugin did. The tab bodies come from new read-only\nview.get APIs on the quest, cp and gq plugins, which no longer register their\nown windows. Each of the three raises a new view_changed event where it used\nto tell the web plugin a provider changed, and the events plugin refreshes on\nthose events and on a 30 second timer.\n\nEach tab is present only while it applies and its label shows the status (Now,\nComp, the time left, the mobs left). The window title badge carries the old tab\nbar text and is highlighted while a quest is available or a global quest is on.\nA new quest, a taken campaign and a global quest update select their tab, and\nfinishing a quest selects GQ, else CP. The quest, cp and gq colour settings and\nnumbermobs live on the events plugin. The noexp menu and badge of the campaign\nwindow are kept. The lock file now pins bastproxy cabed9c7, which has view tab\nselection and coloured tab labels.\n\nDocs: new docs/plugins/events.md and updates to the quest, cp, gq and noexp\npages.\n\nAddresses #353\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: import bastproxy inside the events tests, not at module level\n\nCI collects tests before the session fixture sets BASTPROXY_HOME, and\nimporting bastproxy.libs.webview at module level raised during collection,\nwhich then broke about 1000 other tests. The two events test files now\nimport it inside their helpers and tests, as the other test files do. No\nassertion changes.\n\nAddresses #353\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: mark the Events window change as breaking\n\nThe Events window replaces the separate quest, campaign and global quest\nwindows. This commit records that as a breaking change for the changelog.\n\nAddresses #353\n\nBREAKING CHANGE: the quest, cp and gq plugins no longer register their own\nweb windows; the new events plugin shows them as tabs in one Events window\n(load it with #bp.core.pluginm.load plugins.aardwolf.events).\nThe quest-available colours, the CP mob colours and numbermobs moved from\nthose plugins to the events plugin, so values set before must be set again\nwith #bp.aardwolf.events.set. The public constants WEB_PROVIDER_ADD,\nWEB_PROVIDER_CHANGED, PROVIDER_CURRENT, PROVIDER_SUMMARY,\nPROVIDER_SUMMARY_TITLE, CURRENT_HINTS and SUMMARY_HINTS were removed from\nthe quest, cp and gq libs; use each plugin's view.get API and\n<plugin>_view_changed event instead.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T21:56:07Z",
          "tree_id": "07d9765a4d3ff27756ac16425a7e76ba16c924bf",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1a8c212734160c4c27fd2fc9174d0d12fbb97159"
        },
        "date": 1796939811022,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3124071.457176475,
            "unit": "iter/sec",
            "range": "stddev: 4.1345200735335e-8",
            "extra": "mean: 320.09511104582623 nsec\nrounds: 189036"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 166899.2442537737,
            "unit": "iter/sec",
            "range": "stddev: 8.433260201275877e-7",
            "extra": "mean: 5.991638874526474 usec\nrounds: 174186"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "d0998e34cc2d0d96acf456e230e221e7e21e7468",
          "message": "feat: add a Status tab to the Events window and open activity tabs only while active (merges PR #356, addresses #355)\n\nThe Events window now has an always-first Status tab with one line each for\nthe quest, the campaign and the global quest. The Quest, CP and GQ tabs exist\nonly while that activity is on (a quest active or killed, a campaign taken, a\nGQ joined). A tab that appears takes focus; when the selected tab goes away,\nfocus moves to another open activity tab, else Status. The title badge and its\nhighlight are unchanged.\n\nThe cp and gq plugins gain a read-only status.get API so the events plugin can\nread cantake, shtime and the declared and joined gquests without importing them.\n\nAddresses #355\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-10T22:44:24Z",
          "tree_id": "4e5004f71423f6cda8b48547866c0b8572c7f23a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/d0998e34cc2d0d96acf456e230e221e7e21e7468"
        },
        "date": 1796942709051,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3119152.8848866513,
            "unit": "iter/sec",
            "range": "stddev: 4.888358073779347e-8",
            "extra": "mean: 320.59986698482703 nsec\nrounds: 198847"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 164257.64646794868,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010297328442727137",
            "extra": "mean: 6.087996641271299 usec\nrounds: 172682"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bf2b33b8c5b7490bbc8cae40af6bafe443be7859",
          "message": "feat: separate the Status tab lines in the Events window (merges PR #358, addresses #357)\n\nPut one empty line between the Quest and Campaign lines and between the\nCampaign and GQ lines in status_view, so they no longer look jammed\ntogether. The view format has no line spacing, so a blank line is the\nseparation. Tests now assert the separated lines.\n\nAddresses #357\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T12:09:21Z",
          "tree_id": "63c0ef7fc874e0e9b95e8c8e4d9a8335f4c235a5",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/bf2b33b8c5b7490bbc8cae40af6bafe443be7859"
        },
        "date": 1796990999207,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2914133.758164591,
            "unit": "iter/sec",
            "range": "stddev: 5.1113303662827895e-8",
            "extra": "mean: 343.15514763118836 nsec\nrounds: 190187"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163029.86411673206,
            "unit": "iter/sec",
            "range": "stddev: 9.726432251508316e-7",
            "extra": "mean: 6.133845509948924 usec\nrounds: 172147"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f7a559804d36bdb07d8d0a7fb6a9127c3341183f",
          "message": "feat: drop the repeated Events word from the Events window badge (merges PR #360, addresses #359)\n\nThe badge repeated the window title. It now reads `Q: <time>` while\nwaiting, `Q: -` when the time is not known, `Q: C` when the target is\nkilled, and `GQ` (highlighted) when a global quest is on and there is no\nquest text. `Quest: Now` and `Quest: On` are unchanged. The docs and the\nbadge tests follow.\n\nAddresses #359\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T13:42:59Z",
          "tree_id": "9a1231e86cde153754ee418d5e5f9738bac264b4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f7a559804d36bdb07d8d0a7fb6a9127c3341183f"
        },
        "date": 1796996612472,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4038449.944376432,
            "unit": "iter/sec",
            "range": "stddev: 7.742107092123795e-8",
            "extra": "mean: 247.61975851465158 nsec\nrounds: 199681"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 212118.21925331108,
            "unit": "iter/sec",
            "range": "stddev: 7.7141067072031e-7",
            "extra": "mean: 4.71435223018633 usec\nrounds: 110327"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2e1b6afb077a19967eadf800278c5c4528b1934b",
          "message": "feat: stop a walk when the character cannot move, and wake or stand to continue (merges PR #362, addresses #361)\n\n* feat: stop a walk when the character cannot move, and wake or stand to continue\n\nWhile a goto or walk runs, nine MUD lines that say the character cannot\nmove (locked door, balance, drunk, must stand, water, sitting, asleep,\nno exit, Alas) stop it: one stop goes to the MUD, the core walk or goto\nroute is stopped and the client is told why. A typed mapper stop and the\nGMCP room.wrongdir message also send stop, as in the original plugin.\n\nFor the asleep, standing and sitting lines the proxy waits for the MUD's\nanswer to the stop, sends wake or stand, and resumes once per walk. A\nrepeat only reports. The other lines never resume.\n\nAddresses #361\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: end an unused auto-resume claim and send stop only for an accepted typed stop\n\nA core resume that starts no walk (already there, or no path) raises no\nevent, so the auto-resume claim now ends after 60 seconds and the next\nwalk is not counted as the resumed one. A typed mapper stop sends stop to\nthe MUD only when typed with no argument, as the core command takes\nnone, so help or a typo sends nothing.\n\nAddresses #361\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T16:45:07Z",
          "tree_id": "fac4ed32a703896383ac09e5639e295a69f62d82",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2e1b6afb077a19967eadf800278c5c4528b1934b"
        },
        "date": 1797007538515,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3910175.8062968226,
            "unit": "iter/sec",
            "range": "stddev: 3.2374345898849754e-8",
            "extra": "mean: 255.7429766686275 nsec\nrounds: 190913"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 213479.02637294616,
            "unit": "iter/sec",
            "range": "stddev: 4.4469666981395445e-7",
            "extra": "mean: 4.68430092168871 usec\nrounds: 110449"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "3cdf482113d7c96215148fcd241da9be1b15bce9",
          "message": "feat: port bast_hunt as the hunt plugin (merges PR #389, addresses #366)\n\n* feat: port bast_hunt as a plugin for the hunt trick and auto hunt\n\nAdd the hunt plugin: the hunt trick finds the room a mob is in, and auto\nhunt follows the hunt output toward a mob. The branches of the original\nare ported one by one; the owner-approved differences are listed in\ndocs/plugins/hunt.md.\n\nAuto hunt starts only on a user command and stops on its own when the mob\nis found or not found, after two wrong directions, on a locked door, on a\ndisconnect, on a typed command, or when a mapper walk or goto starts. A\nnew maxsends setting (default 200, range 10-1000) caps the commands one\nhunt sends. The goto stop uses the mapper_goto_started event, so uv.lock\nis refreshed to the bastproxy that raises it.\n\nAddresses #366\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: apply the review decisions to the hunt plugin\n\n- ishere starts off and is on only while a hunt runs, so an idle \"X is\n  here!\" line prints nothing\n- room.info without a number acts as the original's nil room; a\n  char.status without a state is logged; the automapper help names the\n  mapper find\n- hunt commands go through the normal command line path, so other plugins\n  see them; the hunt's own sends do not trip its typed-command stop\n- a typed ha restarts a running auto hunt instead of stopping it\n- a room name starting with a dash reaches the mapper find safely\n\nAddresses #366\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: validate hunt directions before sending\n\nThe hunt plugin now sends only known exit names (north, south, east,\nwest, up, down and their abbreviations) as a direction, and refuses any\nhunt command that holds a control character or the command separator, or\nstarts with the command prefix. Both are read from the core, not\nhard-coded. A refused send is logged and not counted against maxsends.\n\nA bare auto typed during a trick hunt now leaves the trick hunt as it is.\n\nAddresses #366\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T18:44:13Z",
          "tree_id": "cd012df04f2f53526aecf82e8957fc6f44946b43",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/3cdf482113d7c96215148fcd241da9be1b15bce9"
        },
        "date": 1797014690377,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5073871.090753886,
            "unit": "iter/sec",
            "range": "stddev: 3.6254213621588054e-8",
            "extra": "mean: 197.08817628857375 nsec\nrounds: 51790"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 259526.90985527958,
            "unit": "iter/sec",
            "range": "stddev: 3.968205058664326e-7",
            "extra": "mean: 3.853164978374041 usec\nrounds: 136036"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "a788e36f459e3762af47afb6182c5589f6a24cf5",
          "message": "feat: add a character Stats window (merges PR #391, addresses #376)\n\n* feat: add a character Stats window\n\nPort bastmush miniwin_stats as the statwin plugin: one web window with\nStats, Levels, Quests, CPs, GQs and Kills tabs. The Stats tab reads GMCP\nchar data and the other tabs read the stats database through statdb's\nstats.select API.\n\nDifferences from the original (hover hints and popups become expandable\nrows, a column key, colour codes, no window chrome or miniwin commands,\nand fixes for the Moves/Saves widths, Kills header alignment and BT hint\nspacing) are listed in docs/plugins/statwin.md.\n\nAddresses #376\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: show the Stats window hints as hover tooltips\n\nPut each column-header and row-cell hint of the Stats window on its\nspan as a tooltip, as the original showed them on mouseover, and drop\nthe Column key. Only the campaign and global quest rows with mobs stay\nclick-to-expand. Bump the core lock to 60024b2e, which validates the\ntooltip field.\n\nAddresses #376\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: build the Stats window tabs when it loads after the GMCP data\n\nLoading statwin mid-session, with the char GMCP already cached and no\nlater char event, showed only the Stats tab, because the database tabs\nwere built only on a char event. Build the tabs that are not built yet\nwhen the plugin loads, when the view is asked for, and when statdb\nloads after statwin.\n\nAddresses #376\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T22:05:52Z",
          "tree_id": "f0815f3b8846253f48a7c4261b0becb738bfedbf",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/a788e36f459e3762af47afb6182c5589f6a24cf5"
        },
        "date": 1797026793635,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3014813.918938189,
            "unit": "iter/sec",
            "range": "stddev: 5.6896295912354004e-8",
            "extra": "mean: 331.69543026131373 nsec\nrounds: 192790"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163177.47177468214,
            "unit": "iter/sec",
            "range": "stddev: 9.318259118632163e-7",
            "extra": "mean: 6.128296934155315 usec\nrounds: 172742"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "656339ced4a004d76b448e02a71d1b57ba5b6294",
          "message": "fix: register hunt's trigger callbacks as named functions (merges PR #394, addresses #392)\n\nfix: register hunt trigger callbacks as named functions\n\nThe done and door trigger callbacks were functools.partial objects. Core's\nEvent.register reads func.__name__, which a partial lacks, so initialize\nraised AttributeError and hunt did not load. Each callback is now a plain\nfunction named per trigger. A regression test registers every hunt callback\nthrough core's real Event.register.\n\nAddresses #392\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T22:26:44Z",
          "tree_id": "e3ea8d3a7ebb8d175ce5943fc3c6f65b7b43f752",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/656339ced4a004d76b448e02a71d1b57ba5b6294"
        },
        "date": 1797028037394,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3688606.511296183,
            "unit": "iter/sec",
            "range": "stddev: 3.81072537490221e-8",
            "extra": "mean: 271.1050899404822 nsec\nrounds: 194629"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 200762.88080901315,
            "unit": "iter/sec",
            "range": "stddev: 8.195848193215871e-7",
            "extra": "mean: 4.981000451728453 usec\nrounds: 107366"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "299aaded00b40493c8e21073b20ea40654e13ad3",
          "message": "fix: return hunt command output inside the command block (merges PR #398, addresses #395)\n\nThe hunt commands sent their messages straight to the client and returned\nan empty result, so the text appeared above an empty command block and a\nbare trick printed the original's custom help.\n\nThe command's notes are now the lines of its CommandResult. A missing mob\nfor trick, or auto help, returns the standard proxy usage (the same text as\n-h) in place of the custom help. Trigger-time notices stay direct client\nnotices. The dropped help text is an owner-approved difference from the\noriginal, recorded in docs/plugins/hunt.md.\n\nAddresses #395\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T23:18:16Z",
          "tree_id": "dfb296617f9a6a2a181415a3f7779e4ac7b23fdb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/299aaded00b40493c8e21073b20ea40654e13ad3"
        },
        "date": 1797031129963,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6026178.137560267,
            "unit": "iter/sec",
            "range": "stddev: 1.1451940146259045e-8",
            "extra": "mean: 165.94265505812874 nsec\nrounds: 61219"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 302713.3017833445,
            "unit": "iter/sec",
            "range": "stddev: 3.341598651647978e-7",
            "extra": "mean: 3.3034557586627358 usec\nrounds: 155861"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1b12608d1991c3f4633fc4567fedbdbe57d9f5e8",
          "message": "fix: add hunt's ht and ha aliases when it loads after startup (merges PR #400, addresses #396)\n\nfix: add hunt's ht and ha aliases when hunt loads after startup (addresses #396)\n\nThe aliases were added only from the aliases-loaded and post-startup events,\nso a plugin loaded with #bp.core.pluginm.load while the aliases plugin was\nalready loaded never saw either event and got no ht or ha.\n\nAdd the aliases when hunt initializes, if the aliases plugin is loaded. The\ntwo event registrations stay for the other load orders, and an alias the user\nmade under the same name is still left alone.\n\nAddresses #396\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-11T23:25:13Z",
          "tree_id": "9f39b7a45f33280e7900feb77b95ba040905a273",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1b12608d1991c3f4633fc4567fedbdbe57d9f5e8"
        },
        "date": 1797031544007,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4324496.365947723,
            "unit": "iter/sec",
            "range": "stddev: 1.62779680215673e-8",
            "extra": "mean: 231.24080017138544 nsec\nrounds: 44378"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 212164.9865685557,
            "unit": "iter/sec",
            "range": "stddev: 4.821671522661996e-7",
            "extra": "mean: 4.713313050251463 usec\nrounds: 109722"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "16be4fdc990e8cc058e1cbda64d6db9544347719",
          "message": "fix: keep an auto hunt from stopping on its own sends (merges PR #401, addresses #399)\n\nfix: stop the auto hunt from stopping itself on its own sends\n\nThe to-MUD read event carries the line with its line ending (\"hunt goblin\\r\\n\"),\nso the hunt never matched it against the sends it remembered, and took every\none of its own sends for a typed command. The owner of a line sent through\ncore's command.line.run is the commands plugin, not the caller, so the owner\ncheck never matched either. The sent text is now compared without its line\nending.\n\nAdds tests that run the real commands plugin, command.line.run and the to-MUD\nrecords; the old fakes built the line without its ending and hid this.\n\nAddresses #399\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-12T12:24:53Z",
          "tree_id": "b1c461a48ca4b4808dcc861c22c9fea580444eeb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/16be4fdc990e8cc058e1cbda64d6db9544347719"
        },
        "date": 1797078326856,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3149609.3781568157,
            "unit": "iter/sec",
            "range": "stddev: 4.923041939288223e-8",
            "extra": "mean: 317.49968962348294 nsec\nrounds: 191608"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 162939.10550999764,
            "unit": "iter/sec",
            "range": "stddev: 0.000001546521190713151",
            "extra": "mean: 6.137262119305313 usec\nrounds: 171792"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1504d1972cf252fead9de888503607680766b381",
          "message": "fix: open doors behind a custom exit named after a direction (merges PR #402, addresses #397)\n\nfix: treat a custom exit named after a direction as that direction for doors\n\nA custom exit such as `down` beside the plain `d` won the path tie, and the\ndoor handling only knew plain letters, so a goto through a closed door sent\n`down`, learned nothing and stopped.\n\n- a direction word counts as its plain direction for door pre-steps, the\n  closed and wards lines and door learning, and a door flag is shared by the\n  plain exit and its direction-word twins\n- `cexit` refuses a bare direction letter or word, and `importmush` skips\n  such custom-exit rows and counts them as skipped\n- `cexitpurge -d` lists the custom exits named after a direction, and with\n  `-c` deletes them, so the owner removes existing ones by choice\n\nAddresses #397\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-12T12:51:40Z",
          "tree_id": "fecc5d575fe50786345005344787a73ee2ccbb6d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1504d1972cf252fead9de888503607680766b381"
        },
        "date": 1797079936145,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5595544.975412951,
            "unit": "iter/sec",
            "range": "stddev: 1.589952108635882e-8",
            "extra": "mean: 178.71360240942394 nsec\nrounds: 58769"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 271303.47073440714,
            "unit": "iter/sec",
            "range": "stddev: 5.775835622214843e-7",
            "extra": "mean: 3.685909351963105 usec\nrounds: 142430"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "f90d579d14019e458ebbbbfddc3a59b22cf141e1",
          "message": "chore: test that every plugin loads through the real core loader (merges PR #403, addresses #393)\n\nPlugin tests replace core APIs with fakes that accept input the real core\nrefuses, so hunt passed CI while its initialize crashed (#392). Add one test\nthat starts the real core in a child process with a temporary\nBASTPROXY_HOME, no listeners and no MUD, then loads and unloads every plugin\npackage found under src/aardwolf. Document it in adding-a-plugin.md.\n\nAddresses #393\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-12T13:11:38Z",
          "tree_id": "fab5996edde20006bf7d24acdc79114d1ed2e9f4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/f90d579d14019e458ebbbbfddc3a59b22cf141e1"
        },
        "date": 1797081133973,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2728680.956746066,
            "unit": "iter/sec",
            "range": "stddev: 1.983244758942708e-7",
            "extra": "mean: 366.47743574701144 nsec\nrounds: 199641"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 162833.3491761526,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011415445089826093",
            "extra": "mean: 6.141248123062329 usec\nrounds: 171822"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "009438d463dcba1cb5787e52504e70eba0e9e3ee",
          "message": "feat: add a Channels window that collects chats into tabs (merges PR #406, addresses #384)\n\n* feat: add a Channels window that shows chats in tabs\n\nAdd the chatwin plugin, a port of the Aardwolf package's channels window.\nIt captures GMCP comm.channel chats and the info, raid, clan, global quest,\nwarfare, auction and remote social lines into tabs, each with its own\nchannel and non-channel captures, an unread count, optional logging to a\nfile, a timestamp format, and a store API. The window is a web client view\nwith a menu; the original's dialogs are #bp.aardwolf.chatwin commands.\n\nChats still show in the main output; hiding them and the mute list are\ntracked in #404.\n\nAddresses #384\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: tell clients when the chat log cannot be written\n\nWhen writing the chat log file fails, send the original's three\nwhite on red notes to the connected clients as well as logging the\nerror. Link the unread-count follow-up in the docs.\n\nAddresses #384\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: never replace an earlier split chat log\n\nA log split named the file <epoch>-ChatLog.txt, so a second split in\nthe same second replaced the first file on POSIX and failed on\nWindows. Pick the first free name, <epoch>-ChatLog.txt, then\n<epoch>-1-ChatLog.txt, and so on.\n\nAddresses #384\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-12T18:31:46Z",
          "tree_id": "54b323265c35914c927bce42c97d3e7fd43349af",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/009438d463dcba1cb5787e52504e70eba0e9e3ee"
        },
        "date": 1797100337242,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5715084.622934331,
            "unit": "iter/sec",
            "range": "stddev: 1.4857264538319817e-8",
            "extra": "mean: 174.97553684280598 nsec\nrounds: 57121"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 272345.0569493913,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011066854033479637",
            "extra": "mean: 3.671812557206888 usec\nrounds: 147493"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e02c72ffd44a23c0ceaca8ca095ae70af77259fa",
          "message": "feat: port chat echo to hide chats from the main output, with a mute list (merges PR #407, addresses #404)\n\n* feat: port chat echo with a mute list to hide chats from the main output\n\nAdd the chatecho plugin, a port of the original chat echo plugin. It sends\ngmcpchannels on, echoes chats from GMCP, hides them from the main output\nwhile a capture plugin asks for it, and keeps the mute list with timed\nmutes. chatwin now depends on it, drops the chats of muted senders and adds\necho and mute links to its window menu.\n\nAddresses #404\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: add a Chat Echo window that edits the echo and the mutes\n\nThe Edit Channel Echoes, Edit Non-channel Echoes and Edit Mute List items of\nthe Communication Log menu only printed the state. Add a Chat Echo view to\nchatecho with tabs for the channels, the other chats and the mutes. Each echo\nis a link that runs the channels or nonchannels command to flip it, and each\nmute has an unmute link. The view is sent again when an echo or a mute\nchanges, and a new edit command opens it on a tab, which the three menu items\nnow run.\n\nAddresses #404\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: open the Chat Echo window from one chatwin menu item\n\nReplace the Edit Channel Echoes, Edit Non-channel Echoes and Edit Mute List\nitems of the Communication Log menu with one item, Chat Echo settings, that\nruns the chatecho edit command with no tab.\n\nAddresses #404\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: keep only Chat Echo settings of the chatecho items in the chatwin menu\n\nRemove Echo All, Echo None and Add player to Mute List from the\nCommunication Log menu. Echo All and Echo None stay in the Chat Echo window's\nown menu, and the mute prompt comes with #409.\n\nAddresses #404\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-13T00:20:16Z",
          "tree_id": "93c5cfe014cbaa73ff502541d58e099e8495988e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e02c72ffd44a23c0ceaca8ca095ae70af77259fa"
        },
        "date": 1797121251599,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3004644.629311503,
            "unit": "iter/sec",
            "range": "stddev: 5.039611675074343e-8",
            "extra": "mean: 332.81806115924735 nsec\nrounds: 191608"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163973.44107973555,
            "unit": "iter/sec",
            "range": "stddev: 9.647589942606028e-7",
            "extra": "mean: 6.098548602841901 usec\nrounds: 171204"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "49b6d51f547701db65cc8a0283f52124d66bfc42",
          "message": "feat: group the Channels window menu into submenus (merges PR #411, addresses #408)\n\nThe Communication Log menu was one flat list of about 16 items. Group\nthe timestamp formats under Timestamp and the log switches under\nLogging to File, as the original MUSHclient window does. Add new tab,\nMark all tabs read, Show settings and Chat Echo settings stay at the\ntop level. The first Logging to File item reads Enable or Disable\nwithout a check mark, as in the original.\n\nMove the locked bastproxy core from 60024b2e to 11809546 for\nsubmenu support in ViewBuilder.menu_item.\n\nAddresses #408\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-13T10:53:17Z",
          "tree_id": "bafe659edea57471309a7f4118ef4ac473fe04a6",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/49b6d51f547701db65cc8a0283f52124d66bfc42"
        },
        "date": 1797159238574,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3814618.2811300256,
            "unit": "iter/sec",
            "range": "stddev: 4.0130463553145186e-8",
            "extra": "mean: 262.14942788555095 nsec\nrounds: 194629"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 211089.400694109,
            "unit": "iter/sec",
            "range": "stddev: 7.085780337564997e-7",
            "extra": "mean: 4.737329286604524 usec\nrounds: 110583"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1898fcf6d9b9040e4cc739459847c327f9730835",
          "message": "chore: make port parity reviews flag platform gaps as separate decisions (merges PR #415, addresses #413)\n\nAdd the miniwindow principle, an entry-point inventory and the\nplatform gap / mechanism swap / behaviour choice classes to the\nport-plugin skill and porting-parity rule, mirrored across .claude,\n.agents and .github.\n\nAddresses #413\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-13T17:19:25Z",
          "tree_id": "664c742032181b7d3276e110cfdba44d13d93389",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1898fcf6d9b9040e4cc739459847c327f9730835"
        },
        "date": 1797182407530,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5069903.057374747,
            "unit": "iter/sec",
            "range": "stddev: 1.9243385308488628e-8",
            "extra": "mean: 197.24243021676463 nsec\nrounds: 53308"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 260520.74699254308,
            "unit": "iter/sec",
            "range": "stddev: 5.43156893209507e-7",
            "extra": "mean: 3.8384658862836103 usec\nrounds: 139548"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9994f3fa6d86ece9dd2f4e0539f40e7bbaed7f82",
          "message": "feat: ask for the player and minutes when adding a mute from a window (merges PR #417, addresses #409)\n\nThe Chat Echo window menu gets Add player to Mute List and the Mutes tab\ngets an Add mute link. Both ask for the player (required) and the minutes\n(optional, blank mutes until removed), then run the mute command, which\ngives the original's messages. Cancel runs nothing. This uses the view\nprompts of core #1069, so uv.lock now pins core at 88539adc.\n\nAddresses #409\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-13T17:58:59Z",
          "tree_id": "7162ad36066a07a98dd6957fd09aa9c0a1efffb3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9994f3fa6d86ece9dd2f4e0539f40e7bbaed7f82"
        },
        "date": 1797184774889,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3892773.6682287185,
            "unit": "iter/sec",
            "range": "stddev: 3.974617135369662e-8",
            "extra": "mean: 256.886242362767 nsec\nrounds: 191278"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 203041.20038608785,
            "unit": "iter/sec",
            "range": "stddev: 9.429762397965932e-7",
            "extra": "mean: 4.92510878628808 usec\nrounds: 109614"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "26965fc04ad691ab7aa51317ff6fdcab6f986559",
          "message": "fix: keep the Communication Log at its newest chats (merges PR #418, addresses #416)\n\nThe Communication Log view now sets follow_end, so the web client keeps\na tab at its bottom when a chat arrives, keeps the position of a tab the\nuser scrolled up, and opens a selected tab at the bottom. The lock moves\nto a core that accepts follow_end, and vulture is told the new\n_ViewBuilder keyword is a protocol parameter.\n\nThe original chats scroll alias stays unported: the window follows new\nchats now and the user scrolls to the end by hand.\n\nAddresses #416\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-13T21:15:51Z",
          "tree_id": "ea0d897614bd35d7c079dedab56876bfa62ec1eb",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/26965fc04ad691ab7aa51317ff6fdcab6f986559"
        },
        "date": 1797196592479,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3899781.471121846,
            "unit": "iter/sec",
            "range": "stddev: 3.467724520687312e-8",
            "extra": "mean: 256.42462466296377 nsec\nrounds: 191682"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 212503.67049078929,
            "unit": "iter/sec",
            "range": "stddev: 5.296008940909541e-7",
            "extra": "mean: 4.705801070120075 usec\nrounds: 110828"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9fae7b392eb7c938a9897ec33e382dc0fe176697",
          "message": "feat: name, remove and clear Communication Log tabs from the window menu (merges PR #423, addresses #412)\n\nAdd Name This Tab, Remove This Tab and Clear Tab to the window menu, each\nwith a tab dropdown that starts on the shown tab. Name This Tab prefills the\nname box with the chosen tab's name or number. Remove This Tab is greyed out\nwith one tab. Add new tab asks for an optional name and the window switches to\nthe new tab through the tabs node's selected, which changes only on a real add\n(or when the removed tab was the one it names, so it stays valid). The web\nclient shows the neighbour when the shown tab is removed.\n\nThe commands accept a tab id first, then a name or number. tab_name and\ntab_add refuse names over 128 characters; the dropdowns list at most 64 tabs.\nBump bastproxy in uv.lock to core main for fill and default_from.\n\nAddresses #412\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-14T12:19:24Z",
          "tree_id": "6c0d47c2b6e41d1af1d90cf79fcc22558d351caf",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9fae7b392eb7c938a9897ec33e382dc0fe176697"
        },
        "date": 1797250812847,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5067128.55099633,
            "unit": "iter/sec",
            "range": "stddev: 1.4899189300751294e-8",
            "extra": "mean: 197.35043031489184 nsec\nrounds: 52357"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 258524.85070404547,
            "unit": "iter/sec",
            "range": "stddev: 5.321951541778421e-7",
            "extra": "mean: 3.8681000966703265 usec\nrounds: 139665"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4a1a512683d0501c595fa8d2e7c46534e51d7d83",
          "message": "chore(deps): Bump pip-licenses from 5.5.5 to 6.0.1 (merges PR #422)\n\nBumps [pip-licenses](https://github.com/raimon49/pip-licenses) from 5.5.5 to 6.0.1.\n- [Release notes](https://github.com/raimon49/pip-licenses/releases)\n- [Changelog](https://github.com/raimon49/pip-licenses/blob/master/CHANGELOG.md)\n- [Commits](https://github.com/raimon49/pip-licenses/compare/v-5.5.5...v-6.0.1)\n\n---\nupdated-dependencies:\n- dependency-name: pip-licenses\n  dependency-version: 6.0.1\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-12-15T09:39:57Z",
          "tree_id": "b6b978fab2f8f9c088d4499e81d3bc55d59fe9cc",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4a1a512683d0501c595fa8d2e7c46534e51d7d83"
        },
        "date": 1797327635399,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3544828.904325281,
            "unit": "iter/sec",
            "range": "stddev: 3.773477085045329e-8",
            "extra": "mean: 282.10106241794455 nsec\nrounds: 194477"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 183751.45944884227,
            "unit": "iter/sec",
            "range": "stddev: 0.0000014350130794290884",
            "extra": "mean: 5.442133646173337 usec\nrounds: 104526"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "cac1ae8969b08c850d89a8a83e5df4b6cf5c5459",
          "message": "fix: copy docs/plugins into mutmut's run and catch package-file doc reads (merges PR #427, addresses #426)\n\nfix: keep the mutation run from stopping at a hunt test that reads docs/\n\nmutmut's stats run failed on test_automapper_help_does_not_say_mapper_area,\nwhich reads docs/plugins/hunt.md, a file the mutants/ copy lacks. The guard\ntest missed it because its static scan only anchored on the bare __file__,\nnot on <package>.__file__.\n\n- add docs/plugins/ to [tool.mutmut] also_copy (a directory entry; a file\n  entry under a subdirectory crashes mutmut 3.8)\n- teach the scan in test_mutmut_config.py the <package>.__file__ anchor and\n  add a self-test for it\n\nAddresses #426\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-15T11:25:49Z",
          "tree_id": "5d08ebffc9926020127152120300378e85069da6",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/cac1ae8969b08c850d89a8a83e5df4b6cf5c5459"
        },
        "date": 1797333997871,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4160686.9188939636,
            "unit": "iter/sec",
            "range": "stddev: 2.994666038259285e-8",
            "extra": "mean: 240.34492849219959 nsec\nrounds: 199323"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 214023.24296865857,
            "unit": "iter/sec",
            "range": "stddev: 4.5191583519688076e-7",
            "extra": "mean: 4.672389718655181 usec\nrounds: 111075"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "fdc3fc9ac6866101b335dc939598f372ffff8c02",
          "message": "feat: pick a Communication Log tab's captures from the window menu (merges PR #429, addresses #414)\n\n* chore: move the core pin to the multi-select prompt field\n\nAddresses #414\n\nThe Tab Capture Settings dialogs of the Communication Log need the\nmulti-select prompt field of bastproxy core (endavis/bastproxy#1086),\nwhich the pinned commit 55f7e26b lacks. Move the pin to f74952cd.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: pick a Communication Log tab's captures from the window menu\n\nAddresses #414\n\nA Tab Capture Settings submenu holds Edit Channel Captures and Edit\nNon-channel Captures, as in the original window. Each opens a dialog\nwith a Tab dropdown that starts on the shown tab and a multi-select\nlist ticked from the chosen tab's captures. OK applies all ticks at\nonce through the new tab_set_channels and tab_set_nonchannels\ncommands; Cancel changes nothing.\n\n- A stale list (a channel learned while the dialog was open) refuses\n  the change, so nothing is turned off unseen.\n- An item that would not fit in a quarter of the view is shown\n  display-only, so scrollback always has room.\n- Needs a web client with multi-select support\n  (bastproxy-webclient#202).\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: apply capture dialogs to the keys they showed, and place the submenu\n\nAddresses #414\n\nFollows the parity review decisions recorded on #414.\n\n- OK changes only the keys the dialog showed: ticked on, unticked off.\n  A channel learned while the dialog was open keeps its capture. The\n  plugin maps the --listed digest back to the shown keys (last 16\n  lists); the stale-list refusal is gone.\n- An oversized dialog is replaced by two display-only lines that say\n  why and give the typed command.\n- Tab Capture Settings sits right after Name This Tab.\n- The docs describe the union list truthfully, add the parity row and\n  name the pending per-tab list gap (bastproxy#1098,\n  bastproxy-webclient#216).\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* chore: move the core pin to the per-choice option lists\n\nAddresses #414\n\nThe capture dialogs of the Communication Log need the per-choice\n`options` of a prompt field (endavis/bastproxy#1098), which the pinned\ncommit f74952cd lacks. Move the pin to 21fec2fc. Only the bastproxy\nentry of uv.lock changes.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* feat: list only the picked tab's own keys in the capture dialogs\n\nAddresses #414\n\nEach Tab choice of the Edit Channel Captures and Edit Non-channel\nCaptures dialogs now carries `options` (bastproxy#1098): the keys that\ntab has. The list itself stays the union of every tab's keys, as the\nlabel master list, so a client shows only the picked tab's own keys\nand a tick can never add a key the tab lacks.\n\n- The --listed digest now covers the list and each tab's own keys; the\n  plugin remembers them per tab, so OK still changes only the keys the\n  dialog showed for that tab. A typed command may still name any key of\n  the list.\n- The size guard threshold is a third of the view limit: the options\n  grow an item, and 64 tabs with the default channels take about 65 KB.\n- The docs drop the pending platform gap, fix the text on keys a tab\n  lacks and note that a client older than bastproxy-webclient#218 shows\n  the whole list.\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T17:18:24Z",
          "tree_id": "45617e0c51542cce7e882453eb720568272ac2dd",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/fdc3fc9ac6866101b335dc939598f372ffff8c02"
        },
        "date": 1797441543112,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4255775.337616358,
            "unit": "iter/sec",
            "range": "stddev: 1.6878346570143533e-8",
            "extra": "mean: 234.9748096806482 nsec\nrounds: 43716"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 211161.47511928,
            "unit": "iter/sec",
            "range": "stddev: 5.343608961892947e-7",
            "extra": "mean: 4.7357123236382215 usec\nrounds: 110706"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "e7b72f54be9d97a3a4b66fc45ff4301c568012f1",
          "message": "feat: keep the Communication Log's recent lines across a proxy restart (merges PR #430, addresses #410)\n\nfeat: keep the Communication Log's recent lines across a proxy restart (addresses #410)\n\nSave each tab's lines and unread count to scrollback.txt in the chatwin\nplugin data directory, and load them at startup. A client refresh already\nshowed the in-memory lines; a proxy restart lost them.\n\n- The saved_lines setting (default 1000, range 0-1000) caps the saved lines\n  per tab; the live scrollback is unchanged.\n- The save runs from the plugin's save hook, which core calls every 60 s and\n  on shutdown, restart and unload. A dirty flag skips unchanged copies.\n- tab_clear and tab_remove write the saved copy at once.\n- The file is a PersistentDict (version 1): written atomically, a corrupt\n  file is renamed aside, lines of unknown tab ids are ignored on load and\n  dropped at the next save.\n- The saved lines are those left after the view-size trim, with their\n  timestamps and colour codes.\n\nAddresses #410\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Sonnet 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-16T18:29:17Z",
          "tree_id": "1b92cefc0286eb44025aa89449b5429098438ebe",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/e7b72f54be9d97a3a4b66fc45ff4301c568012f1"
        },
        "date": 1797445798133,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5453133.758713167,
            "unit": "iter/sec",
            "range": "stddev: 1.4610767366801695e-8",
            "extra": "mean: 183.38079428221846 nsec\nrounds: 56806"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 281468.49923362874,
            "unit": "iter/sec",
            "range": "stddev: 5.200932990293853e-7",
            "extra": "mean: 3.552795437936253 usec\nrounds: 149143"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ab544b2724a767cd792e32ae2e515b671b9c5446",
          "message": "feat: add a Moons window with moon timers (merges PR #431, addresses #380)\n\n* feat: add a Moons window with moon timers\n\nPort the miniwin_moons plugin from bastmush as plugins.aardwolf.moons: it\ntracks the black, grey and white moons from the MUD's rising and setting\nlines and the GMCP comm.tick event, and shows them in a web client window\nwith the plot, the next union, a title-bar badge and a window menu.\n\nThe window opens on its first view (open_on_first_view), colours are picked\nwith the colour prompt field, and the Toggle items and the show, hide, toggle,\nshade, position and maxlines commands act on the window through the window\naction API. The plugin commands are plot, union, print, report, mreset and\ndefaults. snapshot, info, front, back and max tabs of the original are\ndropped as approved on the issue.\n\nBump the locked bastproxy to a core that has these platform features\n(uv lock --upgrade-package bastproxy).\n\nAddresses #380\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* test: import bastproxy inside the moons tests, not at collection\n\nThe moons test files imported bastproxy at module level, so the import ran\nduring collection, before conftest sets BASTPROXY_HOME in CI. The failed\nfirst import then broke every later bastproxy import in the process.\n\nImport bastproxy inside the tests and fixtures, as the other test files do,\nand copy the three core constants the moons libs used into the libs module so\nit imports no bastproxy; a test checks the copies against core.\n\nAddresses #380\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: match Aardwolf's current moon rise and fall lines\n\nAardwolf now sends \"You see the <moon> moon rise in the <east|west>.\" and\n\"You notice the <moon> moon starting to fall to the <east|west>.\", so the\noriginal's \"rising in the\" and \"falling to the\" triggers never fired. Match\nthe current wording only, with the same meaning as the original's rise and\nfall, as the owner decided on the issue. The final dot is now escaped.\n\nTests feed the current lines and check that the old wording no longer matches;\nthe parity table and the plugin page record the approved change.\n\nAddresses #380\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: use Aardwolf's current moon cycles\n\nReplaying the owner's network logs gives cycles of 48, 28 and 60 ticks and\nticks up of 13, 8 and 16 for the black, grey and white moons; the original's\n50/13, 30/8 and 65/17 produced \"lost the moon\" resets. Use the measured\nvalues, as the owner decided on the issue.\n\nThe tests that depended on the old values are recomputed from the new\nconstants, the run table covers the 1680 tick period, and a brute force\nsearch cross-checks next_union at every position of it. The parity table and\nthe plugin page record the approved change.\n\nAddresses #380\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n* fix: recompute the union countdown when a moon trigger moves a moon\n\nThe \"Three moons are up for N ticks!\" note used a countdown that the rise and\nfall triggers never reset, so after a lost-moon reset the note could say 5\nticks while the window said 4. When a trigger changes a moon's position (a\nfirst-time set and a lost-moon reset included) the countdown is now cleared,\nand the next tick recomputes it from the moons. A trigger that changes\nnothing leaves it alone. This replaces the original's behaviour, as the\nowner decided on the issue.\n\nTests cover the cleared countdown for each trigger, the unchanged case, and a\nlost moon in the middle of a union announcing the recomputed length. The\nparity table (row 8) and the plugin page record the approved change.\n\nAddresses #380\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\n---------\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-17T08:46:17Z",
          "tree_id": "fc8e5c80983967213cab3e6561b234cb8b271084",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ab544b2724a767cd792e32ae2e515b671b9c5446"
        },
        "date": 1797497222024,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5318944.485160385,
            "unit": "iter/sec",
            "range": "stddev: 8.86778650832603e-8",
            "extra": "mean: 188.00722639425075 nsec\nrounds: 56861"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 270104.2305090927,
            "unit": "iter/sec",
            "range": "stddev: 4.0236612602866264e-7",
            "extra": "mean: 3.702274481651765 usec\nrounds: 141024"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "34342b94a87c6a59a77bf744013531909ae0ebec",
          "message": "chore: synchronize with pyproject-template e543f1d (merges PR #433, addresses #432)\n\nSyncs the following template improvements:\n- endavis/pyproject-template#1401, #1399 (accept triaged equivalent mutants\n  in the weekly mutation issue; .config/mutation-accepted.toml, per-shard\n  survivor diffs)\n- endavis/pyproject-template#1397 (projects declare extra doit naming\n  targets in pyproject.toml)\n- endavis/pyproject-template#1396 (doit task rename in consumer notes)\n- endavis/pyproject-template#1395 (full-matrix label tests every Python\n  version on every OS)\n- endavis/pyproject-template#1394 (hook blocks name-based and broadcast\n  process kills)\n- endavis/pyproject-template#1393 (isolate the click context per test)\n- endavis/pyproject-template#1392, #1390, #1389, #1388 (create-issue and\n  create-pr skills, --print-template)\n- codeql-action v4.39.6; dev dependency floors raised to the versions\n  already locked\n\nThe skill lists in .copilot/README.md, AI_SETUP.md and slash-commands.md\nkeep the local port-plugin skill beside upstream's create-issue and\ncreate-pr. The new mutation workflow tests use this project's package\nname in place of the template placeholder.\n\nAddresses #432\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.5 <noreply@anthropic.com>",
          "timestamp": "2026-12-17T18:01:34Z",
          "tree_id": "58f7b4a28a777fef07389f2012dadc79a69f6caa",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/34342b94a87c6a59a77bf744013531909ae0ebec"
        },
        "date": 1797530531655,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2984220.5522580985,
            "unit": "iter/sec",
            "range": "stddev: 4.793450796943264e-8",
            "extra": "mean: 335.09587595438296 nsec\nrounds: 194251"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 163011.1245180229,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010168199582869258",
            "extra": "mean: 6.13455065080198 usec\nrounds: 171557"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2cb1ec53927bbb4685ce7bc6921f439351e22172",
          "message": "chore: synchronize with pyproject-template 30fef38 (merges PR #446, addresses #445)\n\nTakes the 60 template commits since e543f1d. The main changes:\n- the dangerous-command hook is split into an entry file and command_hook/,\n  blocks more destructive, hook-skipping and release commands, and protects\n  local environment files\n- .github/repo-settings.toml with doit repo_settings_check and\n  repo_settings_sync; GitHub settings are not changed by this commit\n- release.yml publishes only from a release tag, and the breaking-change\n  check needs a BREAKING CHANGE footer in a commit message\n- doit pr_merge --keep-branch, safer gh retries and checked tool downloads\n- manage.py check compares three versions by default\n- minor and patch updates of seven development tools\n\npymdown-extensions 14 is a major bump and stays with dependabot. The\nsettings file has no Pages table, because this repository has no Pages site.\n\nAddresses #445\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbBxFsEQW16MiZv7Je\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-22T13:57:10Z",
          "tree_id": "12d7e3ae09f0b027c24e66cb11b9b3acd3dda749",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2cb1ec53927bbb4685ce7bc6921f439351e22172"
        },
        "date": 1797947875203,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3002816.780339993,
            "unit": "iter/sec",
            "range": "stddev: 4.443766848964367e-8",
            "extra": "mean: 333.0206513255115 nsec\nrounds: 194591"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 166566.21451203056,
            "unit": "iter/sec",
            "range": "stddev: 0.0000010216109994294193",
            "extra": "mean: 6.003618458458591 usec\nrounds: 174521"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "49699333+dependabot[bot]@users.noreply.github.com",
            "name": "dependabot[bot]",
            "username": "dependabot[bot]"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "90ba495679c24361678fa5a8df450b74e6353af8",
          "message": "chore(deps): Bump pymdown-extensions from 13.1.2 to 14.0 (merges PR #444)\n\nBumps [pymdown-extensions](https://github.com/facelessuser/pymdown-extensions) from 13.1.2 to 14.0.\n- [Release notes](https://github.com/facelessuser/pymdown-extensions/releases)\n- [Commits](https://github.com/facelessuser/pymdown-extensions/compare/13.1.2...14.0)\n\n---\nupdated-dependencies:\n- dependency-name: pymdown-extensions\n  dependency-version: '14.0'\n  dependency-type: direct:production\n  update-type: version-update:semver-major\n...\n\nSigned-off-by: dependabot[bot] <support@github.com>\nCo-authored-by: dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>",
          "timestamp": "2026-12-22T14:47:58Z",
          "tree_id": "08699c2f052ea3a3a33a29014737bd9fe2d1157f",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/90ba495679c24361678fa5a8df450b74e6353af8"
        },
        "date": 1797950950260,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5004889.803347881,
            "unit": "iter/sec",
            "range": "stddev: 2.322175385288609e-8",
            "extra": "mean: 199.8045989606161 nsec\nrounds: 52127"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 257055.15369920884,
            "unit": "iter/sec",
            "range": "stddev: 5.142405569640356e-7",
            "extra": "mean: 3.890215720670368 usec\nrounds: 137780"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "bfc3e4a0102ccb05845bfd9b18b1a7e5f592baab",
          "message": "feat(iceage): raise an event when an ice age ends (merges PR #451, addresses #372)\n\nThe iceage plugin raised events for the countdown only. It now raises\nev_plugins.aardwolf.iceage_passed for the line that ends an ice age, in\nthe wording Aardwolf sends today.\n\nFirst active still fires after \"Reconnecting to Game\", unlike the\noriginal; the difference is approved and documented.\n\nAddresses #372\n\nBREAKING CHANGE: EVENTS and TRIGGERS of aardwolf.iceage.libs have a third\nentry, for the end of an ice age. Its trigger has no minutes group and its\nevent has no arguments. Nothing was removed or renamed.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-30T13:05:42Z",
          "tree_id": "25a90aea5129a693606330ef6b9da9cf5c3a57e1",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/bfc3e4a0102ccb05845bfd9b18b1a7e5f592baab"
        },
        "date": 1798635985457,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5839285.402808915,
            "unit": "iter/sec",
            "range": "stddev: 1.3938640283760955e-8",
            "extra": "mean: 171.25383176492156 nsec\nrounds: 60998"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 284320.71032433235,
            "unit": "iter/sec",
            "range": "stddev: 5.491314834040784e-7",
            "extra": "mean: 3.517154972141399 usec\nrounds: 152208"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ad5a4070e9f9aaccf4140e50b03c3820dfdf6089",
          "message": "feat(moons): set the moons to 0 when an ice age ends (merges PR #452, addresses #450)\n\nAn ice age puts all three moons back at the start of their cycles while\nthe MUD connection stays open. The plugin kept counting from the old\npositions until each moon was next seen to rise or fall. It now listens\nto the iceage plugin's passed event, sets the moons to 0 and tells the\nclients.\n\nAddresses #450\n\nBREAKING CHANGE: the moons plugin now depends on plugins.aardwolf.iceage,\nwhich is loaded with it. Nothing was removed or renamed.\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-30T13:15:30Z",
          "tree_id": "99e15789b848ff1b83fdc594058fe8f1d3ad8ad7",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ad5a4070e9f9aaccf4140e50b03c3820dfdf6089"
        },
        "date": 1798636568235,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6108585.028651801,
            "unit": "iter/sec",
            "range": "stddev: 1.1669326161323559e-8",
            "extra": "mean: 163.70403216286334 nsec\nrounds: 62681"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 296006.843454,
            "unit": "iter/sec",
            "range": "stddev: 3.3139171544538076e-7",
            "extra": "mean: 3.3783002728293403 usec\nrounds: 152463"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "911d9e629593b45b6b66f3aef1ee214a4080f2f6",
          "message": "chore: fix the type errors mypy 2.5 reports (merges PR #454, addresses #453)\n\nmypy 2.5.0 rejects the two helpers in the hook persistence tests, which\nblocks the development dependency update. Take pyproject-template's\nversion of the file, which annotates the whole result of the hook call.\n\nAddresses #453\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-30T17:41:09Z",
          "tree_id": "014199e5e64f0a4326ede3f0d2e9ccfa8adcd772",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/911d9e629593b45b6b66f3aef1ee214a4080f2f6"
        },
        "date": 1798652509909,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5235192.405001106,
            "unit": "iter/sec",
            "range": "stddev: 1.5760545320384616e-8",
            "extra": "mean: 191.01494704277042 nsec\nrounds: 53628"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 275480.4106287813,
            "unit": "iter/sec",
            "range": "stddev: 5.095356806705043e-7",
            "extra": "mean: 3.630022177321102 usec\nrounds: 147493"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "92d663295917d4d99504d07cd2bc060ba6e9b618",
          "message": "chore: update the locked core to pydatatracker 0.4.2 (merges PR #456, addresses #455)\n\nLock bastproxy to 6ccef66c, which requires pydatatracker 0.4.2.\n\nThe hunt core path test holds the last command and its count as attributes\nof its stand-in commands plugin, where core keeps them since\nendavis/bastproxy#1129. What the tests check does not change.\n\nAddresses #455\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-30T23:17:05Z",
          "tree_id": "aba262764644262b5f032db8b5af667a3604cbe8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/92d663295917d4d99504d07cd2bc060ba6e9b618"
        },
        "date": 1798672677708,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3589453.4323851024,
            "unit": "iter/sec",
            "range": "stddev: 4.630526645782563e-8",
            "extra": "mean: 278.59394719477524 nsec\nrounds: 191498"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 187285.1090638429,
            "unit": "iter/sec",
            "range": "stddev: 8.52217674618972e-7",
            "extra": "mean: 5.339452800057445 usec\nrounds: 102998"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "db37866c57f77922ebaf34deb73097cbde48273d",
          "message": "docs: record the mapper's parity with the MUSHclient mapper (merges PR #463, addresses #424)\n\nAdd a parity section to the mapper page: every command of the original,\nevery action of its map window, and its rules for rooms, routes and MUD\nmessages, each with what this port does and the owner's decision. Each gap\nto close links its issue.\n\nAddresses #424\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-31T12:50:47Z",
          "tree_id": "0184cfed5ea439f3aad368520d5143a77220b585",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/db37866c57f77922ebaf34deb73097cbde48273d"
        },
        "date": 1798721540640,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4964640.517903091,
            "unit": "iter/sec",
            "range": "stddev: 1.4662063366227732e-8",
            "extra": "mean: 201.42445286700612 nsec\nrounds: 51185"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 260113.8159511215,
            "unit": "iter/sec",
            "range": "stddev: 4.6623807602169583e-7",
            "extra": "mean: 3.84447091494714 usec\nrounds: 138198"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "763700162f7e10a8c30e3fdfb469d4a0589d254d",
          "message": "fix(mapper): forget the room in unnumbered rooms and restore the gear after a refused portal (merges PR #464, addresses #459)\n\n* fix(mapper): forget the current room in a room the MUD does not number\n\nA room.info with num 0 or -1 left the last numbered room as the current\none, so flags learned in the unnumbered room were stored on the wrong room\nand the way back was not seen as an arrival. The plugin now forgets the\ncurrent and previous room and tells the core mapper with\nroom.current.clear. A walk, a goto and a recorded custom exit go on.\n\nAddresses #459\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* fix(mapper): put the portal away and wear the gear back when it is refused\n\n\"Magic walls bounce you back.\" only flagged the room, so the portal stayed\non until the next room change, and the rest of the goto was then sent from\na room it was not planned for. The line now drops the held commands and\nrestores the gear at once. A goto ends with a message; a walk goes around.\n\nRequested as part of the work on #459. It covers the refusal line of #436,\nwhich stays open for arrivals in another room and a timeout.\n\nAddresses #459\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* chore: update the locked core for room.current.clear\n\nThe mapper calls the core API room.current.clear, which is in core since\nendavis/bastproxy#1214.\n\nAddresses #459\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* fix(eq): do not take the next room for the destination of a refused portal\n\nAfter \"Magic walls bounce you back.\" the next room within 5 seconds was\nreported as the room the portal leads to, and the mapper learned it. The\nline now forgets the portal use. The portal command also puts the gear\nback on that line instead of after its 5 second wait.\n\nRequested as part of the work on #459.\n\nBREAKING CHANGE: TRIGGERS of aardwolf.eq.libs has a new entry,\neq_portal_refused. Code that lists or counts the eq triggers must expect\nit. No existing trigger, event, API or command changed.\n\nAddresses #459\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* docs: update the mapper parity row for unmappable rooms\n\nAddresses #459\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-31T13:06:43Z",
          "tree_id": "79fcb3fefcf367018882f507739fe126d93f6f65",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/763700162f7e10a8c30e3fdfb469d4a0589d254d"
        },
        "date": 1798722442647,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3350251.4144838713,
            "unit": "iter/sec",
            "range": "stddev: 4.054494517423526e-8",
            "extra": "mean: 298.4850616514274 nsec\nrounds: 193499"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 177062.89154009626,
            "unit": "iter/sec",
            "range": "stddev: 7.730970782291818e-7",
            "extra": "mean: 5.647710772720257 usec\nrounds: 194667"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "5eaee09f8d6989423baf69f399b10005550939fa",
          "message": "feat(mapper): change an exit's level lock from the web map (merges PR #467, addresses #465)\n\n* chore: update the locked core to bastproxy 9f690621 (addresses #465)\n\nBrings in core room actions (#1208) and the mapper changes that follow.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* feat(mapper): change an exit level lock from the web map (addresses #465)\n\nRegister a lockexit room action with the core mapper so a web client can list the\nlevel of each exit and set or remove a lock. It shares the setting code with the\nlockexit command, so cost, destination and door marks are kept and level 0\nremoves the lock. The action is unregistered on uninitialize.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-31T15:59:27Z",
          "tree_id": "7a50ed0ca4d9ed3d36fb369a9fbecd7abbb7e86d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/5eaee09f8d6989423baf69f399b10005550939fa"
        },
        "date": 1798732812299,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 1808352.943228447,
            "unit": "iter/sec",
            "range": "stddev: 7.59438754284563e-8",
            "extra": "mean: 552.9893949876306 nsec\nrounds: 196503"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 142650.16639801135,
            "unit": "iter/sec",
            "range": "stddev: 9.66028132359092e-7",
            "extra": "mean: 7.010156561681661 usec\nrounds: 170329"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "cdc4f2806d296e05dd17aaa2efca2b775134a74c",
          "message": "feat(mapper): give the web map the kind of each room (merges PR #468, addresses #466)\n\nRegister a room.kind callback beside the marker callback. A room's kind is\nthe first of shop, healer, guild, trainer, questor, bank, safe found in its\ndetails; a room with none has no kind, and pk stays a marker. Unloading the\nplugin takes the callback back.\n\nAddresses #466\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2026-12-31T16:08:04Z",
          "tree_id": "9379dcc46b399469d2d725b6d5072d12d7da7faf",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/cdc4f2806d296e05dd17aaa2efca2b775134a74c"
        },
        "date": 1798733324446,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3010105.117927016,
            "unit": "iter/sec",
            "range": "stddev: 4.337994718420434e-8",
            "extra": "mean: 332.2143117342942 nsec\nrounds: 194213"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 165670.53064495992,
            "unit": "iter/sec",
            "range": "stddev: 8.990860605011084e-7",
            "extra": "mean: 6.036076519505144 usec\nrounds: 174217"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "1d26d8794639608e6f3921eb6a340dff09ea4829",
          "message": "feat(mapper): report the game's own runs to the core mapper (merges PR #471, addresses #469)\n\n* chore: update the locked core to bastproxy e9ae9d89 (addresses #469)\n\nBrings in the character.running.set API and the run data provider (core #1224).\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* feat(mapper): report the game's own runs to the core mapper (addresses #469)\n\nOn every GMCP char.status message the plugin passes on whether the state is 12\n(running) to character.running.set of the core mapper, so a web client is told\nwhen a run typed in the game starts. The plugin keeps no state: core ignores\nrepeats, absorbs the first running report after a mapper goto or walk and\ndrops the report on a disconnect or an unload. A missing or non-numeric state\nreports nothing. Each stretch of running the game reports counts as a run, as\nin the original MUSHclient mapper.\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* docs(mapper): say that the original reports one run per goto\n\nThe original ignores the game's running state while a goto or walk is under\nway, so a goto with doors is one run there. Link the issues that will match it.\n\nAddresses #469\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T12:38:04Z",
          "tree_id": "1f9c799343a8b7e04ef7958604bf7752d3126f8d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/1d26d8794639608e6f3921eb6a340dff09ea4829"
        },
        "date": 1798807120222,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 6045737.527795931,
            "unit": "iter/sec",
            "range": "stddev: 5.806379103775535e-8",
            "extra": "mean: 165.40579133685375 nsec\nrounds: 63557"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 293319.3681044647,
            "unit": "iter/sec",
            "range": "stddev: 3.062877936725845e-7",
            "extra": "mean: 3.4092532193232237 usec\nrounds: 152672"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "ca9e05c342296b2dfd133d34b376a6740d95a470",
          "message": "feat(mapper): mark the end of a goto with a hidden echo (merges PR #473, addresses #470)\n\n* chore: update the locked core to bastproxy d8cebccc\n\nIt has goto.end.register, goto.end.unregister and goto.end.set.\n\nAddresses #470\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* feat(mapper): mark the end of a goto with a hidden echo\n\nAfter the last command of a mapper goto the plugin sends an echo with a\nmarker, hides the line, and tells the core mapper that the goto is over. A\ngoto that stops at a door, a portal or a wait is then one run, as in the\noriginal. A cancelled queue ends the goto as well.\n\nFrom level 202 the echo is sent as echo self. No echo is sent for a walk.\n\nAddresses #470\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T17:26:40Z",
          "tree_id": "c0595b183b868e7c51e1ac6388ca54b38356f08a",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/ca9e05c342296b2dfd133d34b376a6740d95a470"
        },
        "date": 1798824433688,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3628748.4166614413,
            "unit": "iter/sec",
            "range": "stddev: 4.154737022562117e-8",
            "extra": "mean: 275.577109564413 nsec\nrounds: 198492"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 198687.61062753628,
            "unit": "iter/sec",
            "range": "stddev: 7.471269456881577e-7",
            "extra": "mean: 5.033026452135557 usec\nrounds: 105020"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "0f944ff5db5ace1b7e62c1bd23db8d0b48d2b3b0",
          "message": "fix(mapper): send stop to the game when a goto is stopped (merges PR #476, addresses #472)\n\n* chore: update bastproxy to bdd1fa91\n\nBrings the travel_stopped event and the travel.set and travel.clear APIs\nthat the mapper plugin needs to send `stop` to the game.\n\nAddresses #472\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* fix(mapper): send stop to the game when a goto is stopped\n\nThe plugin learned of a stop from commands_args_modify, which core does\nnot raise for a command without arguments or for a web request. It now\nhandles travel_stopped, so a typed stop, the web client's Stop and\nCtrl+click, and another plugin's walk.clear all send one `stop` to the\ngame when commands may still be queued there.\n\n- A speedwalk, a grid walk and a resume that waits for the game's reply\n  are recorded with travel.set, so stop ends them too.\n- A plain `next` and a web walkto with no path start the fallbacks, and\n  a walk or goto from any source cancels a speedwalk or grid walk.\n\nBREAKING CHANGE: GRID_CANCEL_COMMANDS of aardwolf.mapper.libs no longer\nlists `stop`. The plugin reacts to a stop through the core event\ntravel_stopped instead. No command, API or event of the plugin changed.\n\nAddresses #472\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T18:52:54Z",
          "tree_id": "60cb28d04d8d3c484b2408b6c2a761fbd9325c40",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/0f944ff5db5ace1b7e62c1bd23db8d0b48d2b3b0"
        },
        "date": 1798829608687,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3032435.7217290504,
            "unit": "iter/sec",
            "range": "stddev: 4.699851582935567e-8",
            "extra": "mean: 329.7679132436201 nsec\nrounds: 197668"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 162080.60186286765,
            "unit": "iter/sec",
            "range": "stddev: 0.000001536312347555554",
            "extra": "mean: 6.1697697843328285 usec\nrounds: 173281"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "67c93e9bb035fff23b0120cb817f7b3fb9913542",
          "message": "feat(mapper): stop a run under way before a new one (merges PR #477, addresses #474)\n\n* chore: update bastproxy to 5d4cb998\n\nBrings the travel.hold APIs, which let the mapper plugin stop the old run\nbefore core starts a new goto or walk, and the resume of a stopped goto.\n\nAddresses #474\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* feat(mapper): stop a run under way before a new one\n\nA new goto, walk, cexit or speedwalk was sent behind an older run, so the\ncharacter ended in the wrong room, and a cexit could store a false exit.\nAs in the original mapper, the plugin now sends one `stop` first, waits\nfor the reply (at most 5 seconds) and starts from the room the character\nis in then. Gotos and walks are held through the core mapper's\ntravel.hold APIs. The newest run wins, and a user's stop, a disconnect\nor an unload drops the waiting one.\n\nA new run also ends a cexit being recorded, and tells the client. A\nsecond cexit replaces the first instead of being refused.\n\nAddresses #474\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T20:34:09Z",
          "tree_id": "919cbe758688e152a5910386816fe9033ed7e857",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/67c93e9bb035fff23b0120cb817f7b3fb9913542"
        },
        "date": 1798835685785,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3014667.0722408006,
            "unit": "iter/sec",
            "range": "stddev: 7.336690763492979e-8",
            "extra": "mean: 331.7115873948563 nsec\nrounds: 190115"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 159263.70550331395,
            "unit": "iter/sec",
            "range": "stddev: 0.0000012246714002925105",
            "extra": "mean: 6.278894471529121 usec\nrounds: 170011"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "be9e0364fc8068bfdd4a72c510cb09062d3acf9c",
          "message": "fix(mapper): let stop end a custom exit being recorded (merges PR #478, addresses #475)\n\n`stop` answered that there was nothing to stop while a cexit was\nrecorded: the commands behind a wait(N) were still sent and the exit was\nstored. The plugin now reports the recording to the core mapper, so a\ntyped stop and the web client's Stop and Ctrl+click end it: one `stop`\ngoes to the game, the waiting commands are dropped and nothing is stored.\n\nAddresses #475\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T21:04:16Z",
          "tree_id": "fc2a258febb6e84b4c2e29be70526c74475ea9c8",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/be9e0364fc8068bfdd4a72c510cb09062d3acf9c"
        },
        "date": 1798837489690,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4263504.543791091,
            "unit": "iter/sec",
            "range": "stddev: 2.1671254129108856e-8",
            "extra": "mean: 234.5488294263207 nsec\nrounds: 45294"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 222088.44224180837,
            "unit": "iter/sec",
            "range": "stddev: 7.887641755880801e-7",
            "extra": "mean: 4.502710676457475 usec\nrounds: 121848"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "8af0f68d328de5e61fc9fdade616df6cd02631cf",
          "message": "fix(mapper): record whole commands in the core mapper test helper (merges PR #481, addresses #479)\n\ncore_world recorded what the core mapper sends one character at a time,\nbecause the core passes one string and the helper extended a list with\nit. A check that a command of the core was not sent could never fail.\nEach command is now one entry. No existing check fails with it.\n\nAddresses #479\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T21:45:47Z",
          "tree_id": "d08f6f844aae7f4854ec128bbcec7d157b965f11",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/8af0f68d328de5e61fc9fdade616df6cd02631cf"
        },
        "date": 1798839985199,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4273008.750198423,
            "unit": "iter/sec",
            "range": "stddev: 1.7495213193089893e-8",
            "extra": "mean: 234.02713602062337 nsec\nrounds: 40957"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 212570.56871761457,
            "unit": "iter/sec",
            "range": "stddev: 5.5464935175989e-7",
            "extra": "mean: 4.70432010429643 usec\nrounds: 109494"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "9f8a153858837548646adaa5a4191ff607151387",
          "message": "feat(mapper): try the speedwalk or hint for a goto with no path from any source (merges PR #483, addresses #480)\n\n* chore: update bastproxy to 291497bb\n\nBrings the goto_failed event, and a stop that also ends a run typed to\nthe game.\n\nAddresses #480\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* feat(mapper): try the speedwalk or hint for a goto with no path from any source\n\nThe speedwalk fallback and the walkto hint worked only for a typed goto,\nbecause the plugin guessed from the typed line. They now start from the\ncore mapper's goto_failed event, so a click in the web client, goto.start\nof another plugin and resume get them too. The plugin's own gotos are\nleft out, and a speedwalk whose goto to the recall room fails ends at\nonce instead of after its timeout.\n\nWith the new core, stop also ends a run typed to the game; the docs and\nthe parity table say so.\n\nAddresses #480\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T22:01:22Z",
          "tree_id": "cf927e9f39e2bdc459d1ec0ab55272fde5bc005e",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/9f8a153858837548646adaa5a4191ff607151387"
        },
        "date": 1798840924403,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 2959097.4506547917,
            "unit": "iter/sec",
            "range": "stddev: 6.469806017260866e-8",
            "extra": "mean: 337.9408811895394 nsec\nrounds: 191242"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 162323.6019113831,
            "unit": "iter/sec",
            "range": "stddev: 9.465982757590151e-7",
            "extra": "mean: 6.160533577525758 usec\nrounds: 170069"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "67cd62a487a51793b8a1c8f2f900108cdcbbfd98",
          "message": "feat(mapper): let resume go for the room asked for after a speedwalk fallback (merges PR #484, addresses #482)\n\n* chore: update bastproxy to 5e48dc19\n\nIt has travel.destination.set, which the mapper needs for resume.\n\nAddresses #482\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* feat(mapper): let resume go for the room asked for after a speedwalk fallback\n\nAfter a stopped or failed speedwalk that was started for a room, resume\nwent on to the Aylor recall room or found nothing to resume. The plugin\nnow names the room to the core mapper, so resume and where use it, with\nthe portal and recall choice it was asked for with. A resume of the\nplugin's own after standing up sends no second stop.\n\nAddresses #482\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T22:58:26Z",
          "tree_id": "41440b5fb28c350b0d12a2ea0f63a6c80c7985b3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/67cd62a487a51793b8a1c8f2f900108cdcbbfd98"
        },
        "date": 1798844355253,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4045921.2546199635,
            "unit": "iter/sec",
            "range": "stddev: 1.6106467679657674e-8",
            "extra": "mean: 247.16249701056796 nsec\nrounds: 41814"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 209867.480339554,
            "unit": "iter/sec",
            "range": "stddev: 5.136640226956133e-7",
            "extra": "mean: 4.7649116403458756 usec\nrounds: 107136"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "368ea9adc0621361e9fefaa5f74539ef35749045",
          "message": "chore(tests): open the test databases without disk syncs (merges PR #486, addresses #485)\n\nThe mapper, statdb and eqdb tests each build a database on disk, and\nwaiting for the disk after every write seems to be what makes the\nWindows CI leg slow. The helpers now turn the syncs off. The databases\nstay real files, so reopening and WAL are tested as before.\n\nAddresses #485\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T23:10:27Z",
          "tree_id": "742d7f586fa38ed92832545f74884f5dbc9430a4",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/368ea9adc0621361e9fefaa5f74539ef35749045"
        },
        "date": 1798845062054,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3931183.559235522,
            "unit": "iter/sec",
            "range": "stddev: 5.365480903888649e-8",
            "extra": "mean: 254.3763182084698 nsec\nrounds: 41124"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 210850.8583437656,
            "unit": "iter/sec",
            "range": "stddev: 0.0000011569991274374824",
            "extra": "mean: 4.742688779429234 usec\nrounds: 110449"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "61a06e36cfaec0735a598aca2b591f03bcec8e8d",
          "message": "fix(mapper): send a goto held behind a portal only from the portal's room (merges PR #488, addresses #436)\n\nAfter a portal item, any next room released the rest of the path, so a\nportal that landed elsewhere sent it from the wrong room, and a portal\nwith no answer held it for ever. Now another room, or 5 seconds without a\nnew one, ends the goto with a message, puts the gear back and leaves it\nfor resume. A walk goes around a portal that gives no answer.\n\nAddresses #436\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T23:37:17Z",
          "tree_id": "9f20ce41a1c35254d45c203511260ce197a63806",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/61a06e36cfaec0735a598aca2b591f03bcec8e8d"
        },
        "date": 1798846673036,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3125170.231304283,
            "unit": "iter/sec",
            "range": "stddev: 5.909408668896245e-8",
            "extra": "mean: 319.9825692639637 nsec\nrounds: 194970"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 171955.22653289762,
            "unit": "iter/sec",
            "range": "stddev: 7.258114771123892e-7",
            "extra": "mean: 5.815467317643206 usec\nrounds: 183723"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "b67a812364b2b233df01014be5a93cdd09789613",
          "message": "fix(mapper): keep a goto's commands behind a wait when a door follows (merges PR #489, addresses #437)\n\nThe open of a later known door made the core mapper split the path, and\nthe second part cancelled what waited behind a wait(N) of the first. From\nthe first wait or portal item of a goto on, the opens are now kept back\nand sent just before their own steps, so the path stays in one piece. A\nsecond portal item no longer loses an open kept back before it.\n\nAddresses #437\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-01T23:42:51Z",
          "tree_id": "1a5ffaf1fbae71ca615ab7cf28ce4f9cecc739cf",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/b67a812364b2b233df01014be5a93cdd09789613"
        },
        "date": 1798847022904,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3056775.3887773324,
            "unit": "iter/sec",
            "range": "stddev: 4.824384814292152e-8",
            "extra": "mean: 327.1421261998534 nsec\nrounds: 196541"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 164866.75226775344,
            "unit": "iter/sec",
            "range": "stddev: 8.058192658061708e-7",
            "extra": "mean: 6.065504331497598 usec\nrounds: 171881"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "2702bc092f6bf82bcdbaae3f7fdca6b71578015d",
          "message": "fix: remove the old trigger callbacks when mobk, noexp or hunt is reloaded (merges PR #490, addresses #435)\n\nThe three plugins registered closures as trigger callbacks. Core finds the\ncallbacks to remove on an unload by their owner, and a closure has none,\nso the old ones stayed and acted again on each line: a kill by slit,\ndisintegrate or banish was raised once more after every reload. They now\nregister bound methods.\n\nAddresses #435\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-02T00:01:00Z",
          "tree_id": "a8d199c968dfda79b7ef3389c5a6fd761fb4c32d",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/2702bc092f6bf82bcdbaae3f7fdca6b71578015d"
        },
        "date": 1798848112025,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5034088.443497471,
            "unit": "iter/sec",
            "range": "stddev: 1.6488922469259487e-8",
            "extra": "mean: 198.6456954866773 nsec\nrounds: 51978"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 256750.12731383776,
            "unit": "iter/sec",
            "range": "stddev: 5.563145690975124e-7",
            "extra": "mean: 3.894837406556192 usec\nrounds: 136706"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "336cc06d2f83e4210d13f615cfa1f78334f5f897",
          "message": "fix(mapper): judge a room exit and a portal with the same level separately (merges PR #491, addresses #438)\n\n* chore: update bastproxy to 5b1eb475\n\nIt asks the requirement callback separately for room exits, portals and\nrecalls.\n\nAddresses #438\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n* fix(mapper): judge a room exit and a portal with the same level separately\n\nA portal or recall counts ten levels per tier and a room exit does not,\nbut the core mapper used one answer for both. The locked core now keeps\nthem apart. Add tests through the real core mapper and say so in the\ndocs.\n\nAddresses #438\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\n---------\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-02T00:12:01Z",
          "tree_id": "d6761b23cc1a3862a9d785769d1254d518896756",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/336cc06d2f83e4210d13f615cfa1f78334f5f897"
        },
        "date": 1798848762396,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 3990362.554599277,
            "unit": "iter/sec",
            "range": "stddev: 1.587259376154657e-8",
            "extra": "mean: 250.603795098118 nsec\nrounds: 41161"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 212123.65111245363,
            "unit": "iter/sec",
            "range": "stddev: 4.836201323587593e-7",
            "extra": "mean: 4.714231509573007 usec\nrounds: 110084"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "70861803091d938da2631781a0a1db35a95cfbc8",
          "message": "fix(mobk): count only the gold lines that belong to the kill (merges PR #492, addresses #439)\n\nGold looted after the prompt, or from another mob's corpse during a\nfight, gave the next kill the wrong name and gold. A gold line now\ncounts only when it belongs to the open kill. A kill still waiting for\nthe prompt at a disconnect is dropped.\n\nBREAKING CHANGE: EVENTS of aardwolf.mobk.libs has a new description text\nfor the kill event. The event's name and payload keys did not change.\n\nAddresses #439\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-02T00:26:52Z",
          "tree_id": "dd9c00dc19eeffa854070fa62476ce18d73726b3",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/70861803091d938da2631781a0a1db35a95cfbc8"
        },
        "date": 1798849673547,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4986635.772887267,
            "unit": "iter/sec",
            "range": "stddev: 1.5679368469503533e-8",
            "extra": "mean: 200.53600173429126 nsec\nrounds: 51900"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 257055.82943494388,
            "unit": "iter/sec",
            "range": "stddev: 4.701378967072378e-7",
            "extra": "mean: 3.890205494262411 usec\nrounds: 137325"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "88a6733a99c245c78d4a923402cd8457ea3b5563",
          "message": "fix(mobk): end a fight that stops without a kill (merges PR #494, addresses #493)\n\nWhen the mob left, or the character died or recalled, the fight stayed\nopen and the next kill got the old mob's name and damage. A fight now\nends at the prompt after GMCP reports no enemy, unless an experience\nline came first. Its damage is kept only for a mob of the same name\nfought next.\n\nAddresses #493\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-02T11:57:06Z",
          "tree_id": "ce5f3d5d0d97a9f5e5b4fddb4fac885ac65f1347",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/88a6733a99c245c78d4a923402cd8457ea3b5563"
        },
        "date": 1798891062738,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5644284.611444578,
            "unit": "iter/sec",
            "range": "stddev: 1.4337350563270245e-8",
            "extra": "mean: 177.1703712410887 nsec\nrounds: 56190"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 272407.7838277443,
            "unit": "iter/sec",
            "range": "stddev: 3.999698275769469e-7",
            "extra": "mean: 3.670967055157076 usec\nrounds: 143042"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "4b867897d8aee24d784af8ad1a4373432f870b03",
          "message": "feat(mapper): start a wait in a goto when the game has carried out the commands before it (merges PR #495, addresses #487)\n\nThe seconds of a wait(N) started when the commands before it were sent,\nso after a long run the next command could come too soon. A goto now\nsends a hidden echo before the wait and starts the seconds when it comes\nback, as the original does. With no echo and no new room for 30 seconds\nthe goto stops with a message.\n\nAddresses #487\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sf2ohc5LRQxtkWRPke\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-02T12:18:50Z",
          "tree_id": "c23d0ab12ba2d7e31729990aeb881b3cb803242c",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/4b867897d8aee24d784af8ad1a4373432f870b03"
        },
        "date": 1798892366260,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 5984640.86854048,
            "unit": "iter/sec",
            "range": "stddev: 3.935060583981457e-8",
            "extra": "mean: 167.0944041532567 nsec\nrounds: 62407"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 288588.758746876,
            "unit": "iter/sec",
            "range": "stddev: 3.236959794564035e-7",
            "extra": "mean: 3.4651384355449193 usec\nrounds: 148589"
          }
        ]
      },
      {
        "commit": {
          "author": {
            "email": "6662995+endavis@users.noreply.github.com",
            "name": "Eric Davis",
            "username": "endavis"
          },
          "committer": {
            "email": "noreply@github.com",
            "name": "GitHub",
            "username": "web-flow"
          },
          "distinct": true,
          "id": "60bad801931c8d2aec076e845d3354b167510b5e",
          "message": "chore: synchronize with pyproject-template 7accfe9 (merges PR #497, addresses #496)\n\nMoves the recorded template commit from 30fef38 to 7accfe9. Nothing\nunder src/ changes.\n\nTemplate improvements taken:\n- Coverage gate for the package alone, set to 95 here\n  (endavis/pyproject-template#1552)\n- Pull request check that a mutation run can start, and a memory limit\n  for its processes (endavis/pyproject-template#1556,\n  endavis/pyproject-template#1555)\n- The source distribution holds only the package and its metadata\n  (endavis/pyproject-template#1549)\n- package_wheel_check compares the wheel's version and data files\n  (endavis/pyproject-template#1550)\n- Only v tags count as version tags (endavis/pyproject-template#1544)\n- Time limit on every workflow job, and CI and CodeQL runs grouped by\n  pull request number (endavis/pyproject-template#1545,\n  endavis/pyproject-template#1541)\n- ci-complete accepts a skipped coverage job only on a full-matrix run\n  (endavis/pyproject-template#1540)\n- Fork pull request approval policy in the repository settings file\n  (endavis/pyproject-template#1580)\n- merge-pr merges from the main checkout when run in a worktree\n  (endavis/pyproject-template#1567)\n- griffe as a direct dev dependency, 1.15.0 to 2.5.0\n  (endavis/pyproject-template#1537)\n- Command hook parsing, and doc command and import checks\n\nProject adaptations:\n- The mutation start check runs on changes to tests/ and docs/plugins/\n- The fake setting.add in tests/test_config_plugin.py has a precise\n  signature instead of a suppressed ANN401\n\nRemoves docs/deployment/, which the template dropped.\n\nAddresses #496\n\n\nClaude-Session: https://claude.ai/code/session_01NXu1sbiVYr6h2fEM3ZC4gX\n\nCo-authored-by: Claude Opus 5.6 <noreply@anthropic.com>",
          "timestamp": "2027-01-02T14:59:11Z",
          "tree_id": "5323968237f989d146d3fabc18b01e6e33d8a213",
          "url": "https://github.com/endavis/bastproxy-aardwolf/commit/60bad801931c8d2aec076e845d3354b167510b5e"
        },
        "date": 1798901992333,
        "tool": "pytest",
        "benches": [
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_convert_level",
            "value": 4964767.677046854,
            "unit": "iter/sec",
            "range": "stddev: 1.6033389756645393e-8",
            "extra": "mean: 201.4192939224944 nsec\nrounds: 51779"
          },
          {
            "name": "tests/benchmarks/test_bench_aardu.py::test_bench_parse_damage_line",
            "value": 257469.98878802347,
            "unit": "iter/sec",
            "range": "stddev: 5.144182088441276e-7",
            "extra": "mean: 3.8839478135189793 usec\nrounds: 139471"
          }
        ]
      }
    ]
  }
}