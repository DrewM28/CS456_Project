# db/repositories/package_repo.py
#
# Packages are now generated in-memory via packageMaker;
# this module is kept for compatibility but is not used for DB reads.
from models.package import Package


class PackageRepository:
    def __init__(self, conn):
        self.conn = conn

    def get_all_packages(self):
        """Stub — packages are generated randomly, not from the DB."""
        return []
