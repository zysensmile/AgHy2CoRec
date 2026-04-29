
## The datasets can be accessed at the URL below: https://pan.quark.cn/s/4a54bc7732fa

## Python venv

We use `uv` to manage H2yCoRec's python venv. You can click this [url](https://docs.astral.sh/uv/) for more details about `uv`.

```bash
uv venv --python 3.12
```

## Dataset

The dataset will be automatically download after you run the repo's code. However, the item/entity/word edger should be built by followed command:

```bash
cd AgHy2CoRec/
uv run run_edger.py -d redial
```

Or download the whole dataset and item/entity/word edger from [here](https://drive.tokisakix.cn/share/EAOsjDMF)

Place the dataset in path `AgHy2CoRec/data`.

## How to run

Run the crslab framework by followed command:

```bash
cd AgHy2CoRec/
uv run run_crslab.py -c config/crs/h2ycorec/redial.yaml -g 0 -s 3407
```
