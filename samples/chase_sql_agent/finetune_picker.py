"""This file contains all of the scripts for finetuning the picker."""

import argparse
import enum
import os

import dotenv
from google.cloud import storage
import vertexai
from vertexai.tuning import sft


dotenv.load_dotenv(override=True)

GCP_PROJECT = os.getenv("GCP_PROJECT")
GCP_REGION = os.getenv("GCP_REGION")

vertexai.init(project=GCP_PROJECT, location=GCP_REGION)


class Modes(enum.Enum):
  TRAIN = "train"
  INFO = "info"
  CANCEL = "cancel"


def upload_training_data_to_gcs(
    training_data_path: str,
    gcs_bucket_name: str,
    gcs_bucket_path: str,
):
  """Uploads the training data to GCS."""
  client = storage.Client()
  bucket = client.bucket(gcs_bucket_name)
  blob = bucket.blob(gcs_bucket_path)
  blob.upload_from_filename(training_data_path)


def train_picker(
    model_name: str,
    train_dataset: str,
    epochs: int,
    adapter_size: int,
    learning_rate_multiplier: float,
    tuned_model_display_name: str,
):
  """Trains the picker.

  Args:
      model_name (str): The model name.
      train_dataset (str): The train dataset.
      epochs (int): The epochs.
      adapter_size (int): The adapter size.
      learning_rate_multiplier (float): The learning rate multiplier.
      tuned_model_display_name (str): The tuned model display name.

  Returns:
      sft.TuningJob: The tuning job.
  """
  sft_tuning_job = sft.train(
      source_model=model_name,
      train_dataset=train_dataset,
      epochs=epochs,
      adapter_size=adapter_size,
      learning_rate_multiplier=learning_rate_multiplier,
      tuned_model_display_name=tuned_model_display_name,
  )
  print(f"Finetuning job: {sft_tuning_job}")


def get_tuning_status(tuning_job_id: str) -> str:
  """Gets the tuning status."""
  job = sft.SupervisedTuningJob(
      f"projects/{GCP_PROJECT}/locations/{GCP_REGION}/tuningJobs/{tuning_job_id}"
  )
  print(f"Tuning job: {job}")
  print(f"Tuning has ended? {job.has_ended}")
  if job.has_ended:
    print(f"Model endpoint to use: {job.tuned_model_endpoint_name}")
  print(f"Tuning job state: {job.state}")


def cancel_tuning_job(tuning_job_id: str) -> None:
  """Cancels the tuning job."""
  job = sft.SupervisedTuningJob(
      f"projects/{GCP_PROJECT}/locations/{GCP_REGION}/tuningJobs/{tuning_job_id}"
  )
  job.cancel()
  print(f"Canceled tuning job: {job}")


if __name__ == "__main__":
  parser = argparse.ArgumentParser(
      description="Finetune picker",
      formatter_class=argparse.RawTextHelpFormatter,
  )
  parser.add_argument(
      "--mode",
      type=Modes,
      default=Modes.TRAIN,
      help="Mode to run the script in",
  )
  parser.add_argument(
      "--training_data_path",
      type=str,
      default=None,
      help="Path to the training data",
  )
  parser.add_argument(
      "--gcs_bucket_name",
      type=str,
      default=None,
      help="GCS bucket name",
  )
  parser.add_argument(
      "--gcs_bucket_path",
      type=str,
      default="picker_training_data/training_data.jsonl",
      help="GCS bucket path",
  )
  parser.add_argument(
      "--gcs_dataset_url",
      type=str,
      default=None,
      help="GCS dataset url",
  )
  parser.add_argument(
      "--model_name",
      type=str,
      default="gemini-1.5-flash-002",
      help="Model name",
  )
  parser.add_argument(
      "--epochs",
      type=int,
      default=10,
      help="Number of epochs",
  )
  parser.add_argument(
      "--adapter_size",
      type=int,
      default=4,
      help="Adapter size",
  )
  parser.add_argument(
      "--learning_rate_multiplier",
      type=float,
      default=1.0,
      help="Learning rate multiplier",
  )
  parser.add_argument(
      "--tuned_model_display_name",
      type=str,
      default="picker_model",
      help="Tuned model display name",
  )
  parser.add_argument(
      "--tuning_job_id",
      type=str,
      default=None,
      help="Tuning job id",
  )
  args = parser.parse_args()
  if args.mode == Modes.TRAIN:
    if args.gcs_dataset_url is None:
      if args.training_data_path is None:
        raise ValueError("Training data path is required")
      if args.gcs_bucket_name is None:
        raise ValueError("GCS bucket name is required")
      upload_training_data_to_gcs(
          training_data_path=args.training_data_path,
          gcs_bucket_name=args.gcs_bucket_name,
          gcs_bucket_path=args.gcs_bucket_path,
      )
      args.gcs_dataset_url = (
          "gs://" + args.gcs_bucket_name + "/" + args.gcs_bucket_path
      )
    train_picker(
        model_name=args.model_name,
        train_dataset=args.gcs_dataset_url,
        epochs=args.epochs,
        adapter_size=args.adapter_size,
        learning_rate_multiplier=args.learning_rate_multiplier,
        tuned_model_display_name=args.tuned_model_display_name,
    )
  elif args.mode == Modes.INFO:
    if args.tuning_job_id is None:
      raise ValueError("Tuning job id is required")
    get_tuning_status(args.tuning_job_id)
  elif args.mode == Modes.CANCEL:
    if args.tuning_job_id is None:
      raise ValueError("Tuning job id is required")
    cancel_tuning_job(args.tuning_job_id)
