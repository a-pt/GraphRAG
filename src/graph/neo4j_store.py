
from neo4j import GraphDatabase


class GraphStore:

    def __init__(self, uri, username, password):

        self.driver = GraphDatabase.driver(
            uri,
            auth=(username, password)
        )

    def add_relationship(
        self,
        source,
        source_type,
        relationship,
        target,
        target_type
    ):

        allowed_labels = {
            "Department",
            "Product",
            "Role",
            "Policy"
        }

        allowed_relationships = {
            "CAN_ACCESS",
            "USES",
            "EXEMPT_FROM",
            "REQUIRES"
        }

        if source_type not in allowed_labels:
            raise ValueError("Invalid source type")

        if target_type not in allowed_labels:
            raise ValueError("Invalid target type")

        if relationship not in allowed_relationships:
            raise ValueError("Invalid relationship")

        query = f"""
        MERGE (s:{source_type} {{name: $source}})
        MERGE (t:{target_type} {{name: $target}})
        MERGE (s)-[:{relationship}]->(t)
        """

        with self.driver.session() as session:
            session.run(
                query,
                source=source,
                target=target
            )

    def close(self):
        self.driver.close()
