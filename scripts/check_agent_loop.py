"""Check tool use and citation validation offline, without an LLM account."""
import os
from types import SimpleNamespace as NS
from unittest.mock import patch

from app.agent import ask


class Message:
    def __init__(self, calls=None, content=None):
        self.tool_calls, self.content = calls, content

    def model_dump(self, **_):
        return {"role":"assistant", "tool_calls":[{"type":"function","id":"test-call",
                "function":{"name":"search_corpus","arguments":'{"query":"file closing"}'}}]}


def main():
    call = NS(id="test-call",function=NS(name="search_corpus",arguments='{"query":"file closing"}'))
    cite = "[cleanup.txt · chunk 2 (#7)]"
    def invoke(answer, rows):
        messages=iter([Message([call]),Message(content=answer)])
        def create(**options):
            return NS(choices=[NS(message=next(messages))])
        client=NS(chat=NS(completions=NS(create=create)))
        with patch.dict(os.environ,LLM_MODEL="offline-test",LLM_API_KEY="offline-test"), patch("app.agent.search",return_value=rows):
            return ask(None,"How do I close a file?",client)
    row=dict(filename="cleanup.txt",document_id="document-1",chunk_index=2,chunk_id=7,score=0.85,text="Use a context manager.")
    result=invoke("Use a context manager. "+cite,[row])
    assert result["citations"] == [dict(citation=cite, document_id="document-1", chunk_index=2)]
    assert cite in result["answer"] and result["trace"][0]["sources"]==[cite]
    invalid=invoke("Unsupported claim. [other.txt · chunk 9 (#100)]",[row])
    assert "could not verify" in invalid["answer"]
    print("Passed offline tool-use and citation checks")


if __name__=="__main__":
    main()
