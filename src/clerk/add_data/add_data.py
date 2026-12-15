from dotenv import load_dotenv
import os
from qcypher import Neo4jBackend, LangChainBackend
from tqdm.auto import tqdm
import re

from pathlib import Path
import sys
import random
import glob
from datetime import date

from clerk.parser import DocumentParser
from clerk.model import DepartmentAssignment, EmailSignature

from langchain_openai import ChatOpenAI
from langchain_openai import OpenAIEmbeddings

from clerk.add_data.initialize import init_db


import json


email_signoffs = [
    "Best regards",
    "Kind regards",
    "Warm regards",
    "Regards",
    "Sincerely",
    "Yours sincerely",
    "Best",
    "All the best",
    "Thanks",
    "Thank you",
    "Many thanks",
    "With appreciation",
    "With gratitude",
    "Respectfully",
    "Warmest regards",
    "Cordially",
    "Best wishes",
    "Cheers",
    "Thank you kindly",
    "With best regards",
    "Yours truly",
    "With thanks",
    "Appreciatively",
    "Have a great day",
    "Have a wonderful day",
    "Looking forward to hearing from you",
    "Looking forward to your response",
    "Thank you for your time",
    "Thanks in advance",
    "Wishing you all the best",
    "Take care",
    "Yours",
    "Email",
    "[INSERT_BOX_LOGO]",
    "[INSERT_HORIZONTAL_LOGO]",
    "E"
]


class DataAdder:
    def __init__(self, init_db_flag: bool = False,
            data_source = "/home/baris/basidex/dataset/corporatebench/data/kb/streamvibe/documents", 
            query_source = "/home/baris/basidex/clerk/src/clerk/queries"):
        load_dotenv("../.env.dev")

        self.data_source = data_source
        self.query_source = query_source + "/cypher"
        self.prompt_source = query_source + "/prompt"

        data_paths = glob.glob(f"{self.data_source}/*")
        self.document_parser = DocumentParser()
        self.data_paths = sorted(data_paths, key=lambda path: self.document_parser.get_source(path)[0] == 're')
        self._init_backend()
        init_db(self.backend) if init_db_flag else None

    def refresh(self):
        self.backend.query_registry.refresh()

    def add(self):
        for data_path in tqdm(self.data_paths, desc="Adding documents"):
            parsed = self.document_parser.parse(data_path)
            self.add_document(parsed)
            self.add_people(parsed)
            self.add_contacts(parsed)
            self.add_signature(parsed)
            self.add_re(parsed)
        
    # ========================== NODE CREATION  ==========================
    def get_signatures(self):
        self.backend.execute(
            "initial.get_signatures",
            identifiers={},
            properties={},
        )
    def add_document(self, parsed):
        meta = parsed.meta

        self.backend.execute(
            "node.merge",
            identifiers={"label": "Document", "property": "file_name"},
            unique_property = meta.file_name,
            properties={
                "file_name" : meta.file_name,
                "subject" : meta.subject,
                "date" : meta.date,
                "body" : parsed.body,
                "raw_text" : parsed.raw_text,
            }
        )
        self.backend.execute(
            "node.add_label",
            identifiers={
                "label": "Document", 
                "property": "file_name", 
                "new_label": meta.source_type.capitalize()
            },
            unique_property=meta.file_name,
            properties={}
        )
    def _add_person(self, person):
        self.backend.execute(
            "node.merge",
            identifiers={"label": "Person", "property": "email"},
            unique_property=person.email,
            properties={"name": person.name, "email" : person.email},
        )

    def add_people(self, parsed):
        meta = parsed.meta
        from_person = [meta.from_person]
        to_people = meta.to_person
        organizer = [meta.organizer] if meta.organizer is not None else []
        attendees = meta.attendees if meta.attendees is not None else []

        all_people = from_person + to_people + organizer + attendees
        [self._add_person(person) for person in all_people]
    

    def add_signature(self, parsed):
        from_person = parsed.meta.from_person
        signature = parsed.signature
        if signature is None or signature.strip() == "":
            return
        self.backend.execute(
            "node.merge",
            identifiers={"label": "Signature", "property": "content"},
            unique_property=signature,
            properties={"content": signature}
        )
        self.backend.execute(
            "relationships.add_u",
            identifiers={
                "source_label": "Person",
                "source_property": "email",
                "target_label": "Signature",
                "target_property": "content",
                "relationship_type": "SIGNED",
            },
            source_value=from_person.email,
            target_value=signature,
            properties={},
        )
        self.backend.execute(
            "relationships.add_u",
            identifiers={
                "source_label": "Document",
                "source_property": "file_name",
                "target_label": "Signature",
                "target_property": "content",
                "relationship_type": "HAS_SIGNATURE",
            },
            source_value=parsed.meta.file_name,
            target_value=signature,
            properties={},
        )
    # ========================= RELATIONSHIP CREATION ==========================
    def _add_from(self, email, file_name, relationship_type):
        #SENT, RECEIVED, ATTENDED, ORGANIZED
        self.backend.execute(
            "relationships.add_u",
            identifiers={
                "source_label": "Person",
                "source_property": "email",
                "target_label": "Document",
                "target_property": "file_name",
                "relationship_type": relationship_type,
            },
            source_value=email,
            target_value=file_name,
            properties={},
        )

    def add_contacts(self, parsed):
        from_person = parsed.meta.from_person
        self._add_from(from_person.email, parsed.meta.file_name, "SENT")

        to_people = parsed.meta.to_person
        for to_person in to_people:
            self._add_from(to_person.email, parsed.meta.file_name, "RECEIVED")

        if parsed.meta.organizer is not None:
            self._add_from(parsed.meta.organizer.email, parsed.meta.file_name, "ORGANIZED")

        if parsed.meta.attendees is not None:
            for attendee in parsed.meta.attendees:
                self._add_from(attendee.email, parsed.meta.file_name, "ATTENDED")

    def add_re(self, parsed):
        if parsed.re is None:
            return
        re_email = parsed.re
        date = re_email.date
        sender = self._identify_sender(re_email.sender, parsed.meta)
        body = re_email.body
        if sender is None:
            print(f"Sender {re_email.sender} not found in meta. Skipping RE email.")
            return

        #find the original email in the database
        emails =  self.backend.execute(
            "relationships.find",
            identifiers={
                "source_label": "Person",
                "relationship_type": "SENT",
                "target_label": "Document",
            },
            target_properties={"date": date},
            source_properties={"email": sender.email},
        )
        email = self._identify_email(body, emails)
        if email is None:
            print(f"No matching original email found for RE email sent by {sender.name} on {date}. Skipping RE email.")
            return
        
        self.backend.execute(
            "relationships.add_u",
            identifiers={
                "source_label": "Document",
                "source_property": "file_name",
                "target_label": "Document",
                "target_property": "file_name",
                "relationship_type": "REPLIED_TO",
            },
            source_value=parsed.meta.file_name,
            target_value=email["target"]["file_name"],
            properties={},
        )

    # ========================= HELPER FUNCTIONS ==========================
    def _identify_sender(self, sender, meta):
        all_people = [meta.from_person] + meta.to_person
        all_people += [meta.organizer] if meta.organizer is not None else []
        all_people += meta.attendees if meta.attendees is not None else []

        for person in all_people:
            if person.name == sender:
                return person
        return None

    def _normalize_text(self, text):
        # Convert to lowercase
        text = text.lower()

        # Remove extra whitespace and newlines
        text = re.sub(r'\s+', ' ', text)

        # Remove leading/trailing whitespace
        text = text.strip()

        return text

    def _identify_email(self, re_body, emails):
        normalized_re_body = self._normalize_text(re_body)

        for email in emails:
            if not 'body' in email['r'][2]:
                continue
            normalized_email_body = self._normalize_text(email['r'][2]['body'])
            if normalized_re_body[:len(normalized_email_body)] == normalized_email_body:
                return email
        return None
    # ========================== INITIALIZATION ==========================
    def _init_backend(self):
        self.backend = Neo4jBackend(
            uri=os.getenv("NEO4J_URI"),
            username=os.getenv("NEO4J_USERNAME"),
            password=os.getenv("NEO4J_PASSWORD"),
            database=os.getenv("NEO4J_DATABASE"),
            query_registry_path=self.query_source,
        )

        self.prompt_backend = LangChainBackend(
            query_registry_path=self.prompt_source,
        )

    # ======================== EMBEDDINGS ==========================
    def _init_embedding_model(self):
        self.embedding_model = OpenAIEmbeddings(
            model="Qwen/Qwen3-Embedding-4B",
            base_url="http://localhost:8006/v1",
            api_key="EMPTY",
        )

    def _embed_document(self, text: str):
        if not hasattr(self, 'embedding_model'):
            self._init_embedding_model()
        return self.embedding_model.embed_query(text)
    def _embed_documents(self, texts: list[str]):
        if not hasattr(self, 'embedding_model'):
            self._init_embedding_model()
        return self.embedding_model.embed_documents(texts)

    def create_embeddings(self):
        if not hasattr(self, 'embedding_model'):
            self._init_embedding_model()
        documents = self.backend.execute(
            "node.get_nodes",
            identifiers={"label": "Document"},
            properties={},
        )

        for document in tqdm(documents, desc="Creating embeddings"):
            #check if body exists
            if 'body' not in document['n'] or document['n']['body'] is None:
                continue
            embedding = self._embed_document(document['n']["body"])
            self.backend.execute(
                "node.merge",
                identifiers={"label": "Document", "property": "file_name"},
                unique_property=document['n']["file_name"],
                properties={"embedding": embedding},
            )


    # ======================== SIGNATURE PARSING ==========================
    def _parse_signatures(self, person_info, signatures):
        signature_set = set()
        name = person_info['name']
        email = person_info['email']
        for signature in signatures:
            for line in signature['content'].split('\n'):
                line = re.sub(re.escape(email), '', line.strip(), flags=re.IGNORECASE).strip()
                normalized = re.sub(r'[,.!:]+$', '', line).strip()
                if normalized in email_signoffs or normalized == name or normalized in name.split(' '):
                    continue
                if normalized.startswith("CONFIDENTIALITY NOTICE") or normalized.startswith("-------------------------------------------------"):
                    continue
                signature_set.add(normalized)
        return list(signature_set)
                
    def _merge_person_signatures(self, data):
        person_info = data['Person']
        signatures = data['Signatures']
        signatures = self._parse_signatures(person_info, signatures)

        return signatures
    def merge_signatures(self):
        people = self.backend.execute(
            "initial.get_signatures",
            identifiers={},
            properties={},
        )
        self.backend.execute(
            "initial.delete_all_signatures",
            identifiers={},
            properties={},
        )
        for person in tqdm(people):
            signatures = self._merge_person_signatures(person)
            self.backend.execute(
                "initial.add_merged_signature",
                identifiers={},
                email=person['Person']['email'],
                content='\n'.join(signatures).strip(),
            )

    def _init_signature_parser(self):
        llm = ChatOpenAI(
            model="Qwen/Qwen4-35B",
            base_url="http://localhost:8005/v1",
            api_key="EMPTY",
            temperature=0.7,
            top_p=0.95,
            extra_body={
                "top_k" : 20,
                "chat_template_kwargs": {
                    #"enable_thinking": False,
                    "reasoning_effort" : "high"
                }
            },
            max_tokens=10000,
        )

        structured_llm = llm.with_structured_output(EmailSignature)

        prompt = self.prompt_backend.execute("parse_signature")

        self.signature_chain = prompt | structured_llm

    def _parse_signature(self, person, signature_text: str) -> dict:
        if not hasattr(self, 'signature_chain'):
            self._init_signature_parser()
        while True:
            try:
                result = self.signature_chain.invoke({
                    "name": person['name'],
                    "email": person['email'],
                    "signature": signature_text
                })
                if result is not None:
                    return self._clean_dict(result.model_dump())
                print(f"Error parsing signature: result is None. Retrying...")
                print(f"Signature text: {signature_text}")
            except Exception as e:
                print(f"Error parsing signature: {e}. Retrying...")
                print(f"Signature text: {signature_text}")
            
    def _clean_dict(self, data: dict) -> dict:
        null_strings = {"", "none", "null", "n/a", "na"}
        cleaned = {}

        for key, value in data.items():
            if value is None:
                continue

            if isinstance(value, str):
                value = value.strip()
                if value.casefold() in null_strings:
                    continue
            elif isinstance(value, list):
                value = [item.strip() if isinstance(item, str) else item for item in value]
                value = [
                    item for item in value
                    if item is not None
                    and not (isinstance(item, str) and item.casefold() in null_strings)
                ]
                if not value:
                    continue

            cleaned[key] = value

        return cleaned


    def parse_signatures(self):
        signatures = self.backend.execute("initial.get_signatures")
        os.remove("parsed_signature_log.txt") if os.path.exists("parsed_signature_log.txt") else None
        for signature in tqdm(signatures, desc="Parsing signatures"):
            person = signature['Person']
            signature_text = signature['Signatures'][0]['content']

            parsed_signature = self._parse_signature(person, signature_text)
            
            with open(f"parsed_signature_log.txt", "a") as log_file:
                log_file.write(f"Signature for {person['name']} ({person['email']}):\n")
                log_file.write(f"Original: \n{signature_text}\n")
                log_file.write("*" * 10 )
                log_file.write(f"Parsed: \n{json.dumps(parsed_signature, indent=2)}\n")
                log_file.write(f"{'='*40}\n")
            
            department = parsed_signature.get("department")
            team = parsed_signature.get("team")
            if department is not None:
                self.backend.execute(
                    "node.merge",
                    identifiers={"label": "Department", "property": "name"},
                    unique_property=department,
                    properties={"name": department},
                )
                self.backend.execute(
                    "relationships.add_u",
                    identifiers={
                        "source_label": "Person",
                        "source_property": "email",
                        "target_label": "Department",
                        "target_property": "name",
                        "relationship_type": "BELONGS_TO_DEPARTMENT",
                    },
                    source_value=person['email'],
                    target_value=department,
                    properties={},
                )
                del parsed_signature["department"]
            if team is not None:
                self.backend.execute(
                    "node.merge",
                    identifiers={"label": "Team", "property": "name"},
                    unique_property=team,
                    properties={"name": team},
                )
                self.backend.execute(
                    "relationships.add_u",
                    identifiers={
                        "source_label": "Person",
                        "source_property": "email",
                        "target_label": "Team",
                        "target_property": "name",
                        "relationship_type": "BELONGS_TO_TEAM",
                    },
                    source_value=person['email'],
                    target_value=team,
                    properties={},
                )
                del parsed_signature["team"]

            #print(f"Parsed signature for {person['name']} ({person['email']}): {parsed_signature}")
            self.backend.execute(
                "node.merge",
                identifiers={"label": "Person", "property": "email"},
                unique_property=person['email'],
                properties=parsed_signature,
            )
            #print(f"Parsed signature for {person['name']} ({person['email']}): {parsed_signature}")
            #return
        self.backend.execute(
            "initial.delete_all_signatures",
            identifiers={},
            properties={},
        )

    # ======================= DEPARTMENT ASSIGNMENT ==========================
    def _init_department_assigner(self):
        llm = ChatOpenAI(
            model="Qwen/Qwen4-35B",
            base_url="http://localhost:8005/v1",
            api_key="EMPTY",
            temperature=0.7,
            top_p=0.95,
            extra_body={
                "top_k": 20,
                "chat_template_kwargs": {
                    "reasoning_effort": "high",
                }
            },
            max_tokens=10000,
        )
        structured_llm = llm.with_structured_output(DepartmentAssignment)
        prompt = self.prompt_backend.execute("find_departments")
        self.department_chain = prompt | structured_llm

    def assign_department_head(self):
        # Checked that it works conditionally
        """Assign department heads based on available information."""
        results = self.backend.execute("departments.get_department_heads")
        count = self.backend.execute("departments.count")[0]['count']
        if len(results[0]['results']) != count:
            print(f"Warning: Expected {count} department heads, but got {len(results[0]['results'])} results.")
            return results
        for res in results[0]['results']:
            person = res['person']
            department = res['department']

            self.backend.execute(
                "relationships.add_u",
                identifiers={
                    "source_label": "Person",
                    "source_property": "email",
                    "target_label": "Department",
                    "target_property": "name",
                    "relationship_type": "HEADS_DEPARTMENT",
                },
                source_value=person['email'],
                target_value=department['name'],
                properties={},
            )    
    def assign_missing_departments(self):
        """Assign unassigned people when their profile clearly supports a match.

        Returns counts for assigned people, unresolved people, and invalid
        model selections. Unresolved or invalid results are left unchanged.
        """
        departments = self.backend.execute("departments.gather_jobtitle")
        department_context = [
            {
                "department_name": row["d"]["name"],
                "job_titles": [title for title in row["uniqueJobTitles"] if title],
            }
            for row in departments
        ]


        people = self.backend.execute("people.without_department")


        if not hasattr(self, "department_chain"):
            self._init_department_assigner()

        valid_departments = {department["department_name"] for department in department_context}
        assigned = unresolved = invalid = 0
        departments_json = json.dumps(department_context, ensure_ascii=False)

        for row in tqdm(people, desc="Assigning departments"):
            person = dict(row["p"])
            person_context = {
                key: value for key, value in person.items()
                if key != "embedding"
            }
            result = self.department_chain.invoke({
                "person": json.dumps(person_context, ensure_ascii=False, default=str),
                "departments": departments_json,
            })

            department = result.department
            if department is None:
                unresolved += 1
                continue
            if department not in valid_departments:
                print(
                    f"Ignoring invalid department selection {department!r} "
                    f"for {person.get('email', person.get('name', 'unknown person'))}."
                )
                invalid += 1
                continue

            self.backend.execute(
                "relationships.add_u",
                identifiers={
                    "source_label": "Person",
                    "source_property": "email",
                    "target_label": "Department",
                    "target_property": "name",
                    "relationship_type": "BELONGS_TO_DEPARTMENT",
                },
                source_value=person["email"],
                target_value=department,
                properties={},
            )
            assigned += 1

        summary = {"assigned": assigned, "unresolved": unresolved, "invalid": invalid}
        print(f"Department assignment complete: {summary}")
        self.assign_department_head()
        return summary

    # ======================== MERGE DUPLICATE PEOPLE ==========================
    def merge_duplicate_people(self):
        merged_count = 0

        while True:
            pairs = self.backend.execute("initial.match_duplicate_person")
            merge_candidate = None

            for pair in pairs:
                person1 = pair['person1']
                person2 = pair['person2']
                shared_keys = (person1.keys() & person2.keys()) - {"email", "name"}
                is_duplicate = any(
                    person1[key] == person2[key] for key in shared_keys
                ) if len(shared_keys) > 0 else True

                if not is_duplicate:
                    print(
                        f"Non duplicate pair found: {person1['email']} and "
                        f"{person2['email']}. Skipping merge."
                    )
                    continue

                person1_is_company = person1['email'].casefold().endswith("@streamvibestudios.com")
                person2_is_company = person2['email'].casefold().endswith("@streamvibestudios.com")
                if not person1_is_company and not person2_is_company:
                    print(
                        f"No @streamvibestudios.com address found for duplicate pair "
                        f"{person1['email']} and {person2['email']}. Skipping merge."
                    )
                    continue

                if person2_is_company and not person1_is_company:
                    person1, person2 = person2, person1
                merge_candidate = (person1, person2)
                break

            if merge_candidate is None:
                break

            primary, duplicate = merge_candidate
            primary_email = primary['email']
            duplicate_email = duplicate['email']
            merged_properties = dict(duplicate)
            merged_properties.update(primary)

            # Keep the primary value on scalar conflicts; combine list-valued
            # attributes so neither person's accumulated information is lost.
            for key in (primary.keys() & duplicate.keys()) - {"email", "name"}:
                primary_value = primary[key]
                duplicate_value = duplicate[key]
                if isinstance(primary_value, list) and isinstance(duplicate_value, list):
                    merged_properties[key] = list(primary_value)
                    for value in duplicate_value:
                        if value not in merged_properties[key]:
                            merged_properties[key].append(value)

            other_emails = []
            for value in (
                primary.get("other_emails", []),
                duplicate.get("other_emails", []),
                [duplicate_email],
            ):
                values = value if isinstance(value, list) else [value]
                for email in values:
                    if email and email.casefold() != primary_email.casefold() and email not in other_emails:
                        other_emails.append(email)

            merged_properties["email"] = primary_email
            merged_properties["other_emails"] = other_emails

            # Copy the duplicate's relationships before deleting its node.
            relationships = self.backend.execute(
                "initial.get_person_relationships",
                identifiers={},
                email=duplicate_email,
            )
            for relationship in relationships:
                other_properties = relationship["other_properties"]
                other_labels = relationship["other_labels"]
                target_identifiers = {
                    "Person": "email",
                    "Document": "file_name",
                    "Signature": "content",
                    "Department": "name",
                    "Team": "name",
                }
                target = next(
                    (
                        (label, property_name)
                        for label, property_name in target_identifiers.items()
                        if label in other_labels and property_name in other_properties
                    ),
                    None,
                )
                if target is None:
                    raise ValueError(
                        f"Cannot safely migrate {relationship['relationship_type']} "
                        f"relationship from {duplicate_email}: unsupported target."
                    )
                other_label, other_property = target

                if relationship["person_is_source"]:
                    source_label, source_property, source_value = "Person", "email", primary_email
                    target_label = other_label
                    target_property = other_property
                    target_value = other_properties[other_property]
                else:
                    source_label = other_label
                    source_property = other_property
                    source_value = other_properties[other_property]
                    target_label, target_property, target_value = "Person", "email", primary_email

                self.backend.execute(
                    "relationships.add_d",
                    identifiers={
                        "source_label": source_label,
                        "source_property": source_property,
                        "target_label": target_label,
                        "target_property": target_property,
                        "relationship_type": relationship["relationship_type"],
                    },
                    source_value=source_value,
                    target_value=target_value,
                    properties=relationship["relationship_properties"],
                )

            self.backend.execute(
                "node.merge",
                identifiers={"label": "Person", "property": "email"},
                unique_property=primary_email,
                properties=merged_properties,
            )
            self.backend.execute(
                "node.detach_delete",
                identifiers={"label": "Person", "property": "email"},
                unique_property=duplicate_email,
            )
            merged_count += 1

        print(f"Merged {merged_count} duplicate people.")


