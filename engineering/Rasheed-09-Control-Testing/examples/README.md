# Synthetic fixtures

All records in [populations.json](populations.json) are fictional. No source was queried. Day numbers are relative to the month selected with `--period`. Duplicate observations on one day count as one eligible day. Other controls take distinct synthetic item IDs. An empty list means the source was checked and returned zero eligible items; an omitted control or an explicit unavailable reason means the source was not obtained.

From the Project 09 engineering folder, use a fresh temporary directory:

```bash
run_dir=$(mktemp -d)
python3 -B control_sampler.py sample --input examples/populations.json --control 8.15 --period 2000-03 --seed 7 --output "$run_dir/sample.json"
python3 -B control_sampler.py sample --input examples/populations.json --control 8.15 --period 2000-03 --seed 7 --output "$run_dir/redraw.json"
cmp "$run_dir/sample.json" "$run_dir/redraw.json"
python3 -B control_sampler.py record --input examples/populations.json --control 8.15 --period 2000-03 --seed 7 --item 2000-03-02 --design pass --operating exception --reference SYN-WP-A --history "$run_dir/results.jsonl"
python3 -B control_sampler.py record --input examples/populations.json --control 8.15 --period 2000-03 --seed 7 --item 2000-03-02 --design pass --operating pass --reference SYN-WP-B --history "$run_dir/results.jsonl"
python3 -B control_sampler.py record --input examples/populations.json --control 8.16 --period 2000-03 --seed 7 --history "$run_dir/results.jsonl"
python3 -B control_sampler.py record --input examples/populations.json --control 8.13 --period 2000-03 --seed 7 --history "$run_dir/results.jsonl"
```

Expected: March 2, 12, 15, 19 and 28 from ten distinct days. The first two history entries retain the exception and the retest separately. The third says `input_unavailable` with source and reason; the fourth says `verified_empty`. Neither gives an operating result. Fewer than five available days are reported as `insufficient_days`, never a full test.

Copy the [workpaper](../WORKPAPER.md) by hand for each control. For this exercise use the logging procedure, both synthetic workpaper references and both outcomes above. This illustrates a retest, not a finding about a real system. Delete the temporary directory after the exercise.
