import os


async def delete_file(file_path: str) -> bool:
    try:
        # Delete the file if it exists
        if os.path.exists(file_path):
            os.remove(file_path)
            return True 
        else:
            print(f"File {file_path} does not exist, cannot delete.")
            return False

    # Handle errors
    except Exception as e:
        print(f"Error deleting file {file_path}: {e}")
        return False