from pydantic import BaseModel, Field, ConfigDict, field_validator
from datetime import date as DateType

class Person(BaseModel):
    name: str = Field(..., description="The name of the person")
    email: str = Field(..., description="The email address of the person")

    def __str__(self):
        return f"{self.name} <{self.email}>"

class DocumentMeta(BaseModel):
    model_config = ConfigDict(extra="ignore")
    file_name: str = Field(..., description="Source file name of the document")
    source_type: str = Field(..., description="The source type of the document (e.g., email, meeting, etc.)")
    from_person : Person = Field(..., description="The sender of the document", alias="From")
    to_person: list[Person] = Field(..., description="The recipients of the document", alias="To")
    date: DateType = Field(..., description="The date of the document", alias="Date")
    subject: str = Field(..., description="The subject of the document", alias="Subject")
    #source_name: str | None = Field(..., description="The name of the source document", alias="Source Name")
    organizer: Person | None = Field(default=None, description="The organizer of the document", alias="Organizer")
    attendees: list[Person] | None = Field(default=None, description="The attendees of the document", alias="Attendees")

    def __str__(self):
        return "\n".join([
            f"File name: {self.file_name}",
            f"From: {self.from_person}",
            f"To: {', '.join(str(p) for p in self.to_person)}",
            f"Subject: {self.subject}",
            f"Date: {self.date}",
            f"Organizer: {self.organizer}",
            f"Attendees: {', '.join(str(p) for p in self.attendees) if self.attendees else 'None'}",
            f"Source Type: {self.source_type}"
        ])

class ReEmail(BaseModel):
    date: DateType = Field(..., description="The date of the reply email")
    sender: str = Field(..., description="The sender of the reply email")
    body: str = Field(..., description="The content of the reply email")

class Document(BaseModel):
    raw_text: str = Field(..., description="The raw text of the document")
    meta: DocumentMeta = Field(..., description="The metadata of the document")
    body: str | None = Field(default=None, description="The body of the document")
    signature: str | None = Field(default=None, description="The signature of the document")
    re: ReEmail | None = Field(default=None, description="The reply email of the document")

    def __str__(self):
        return (
            f"{self.meta}\n"
            f"---------------------\n"
            f"{self.body}\n"
            f"---------------------\n"
            f"{self.signature}\n"
        )


