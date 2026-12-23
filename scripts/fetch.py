# Downloads the text table of the dataset at one fixed revision. The audio is not needed for scoring.
import sys
from huggingface_hub import HfApi, hf_hub_download
D, REV = 'ThinkVoiceAI/ThinkVoice-Santral', 'ea51908e5fd5c9a35b16aa8cfac809e7fea379bd'
for s in HfApi().dataset_info(D, revision=REV).siblings:
    if not s.rfilename.endswith('.wav') and not s.rfilename.startswith('.'):
        print(hf_hub_download(D, s.rfilename, repo_type='dataset', revision=REV, local_dir=sys.argv[1]))
