from chains.optimized_qa_chain import ultra_fast_qa_chain
import argparse
import sys
from typing import Dict, Any
from datetime import datetime
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor
import re

FORMAT = {
    "header": "\033[1;36m",
    "success": "\033[1;32m",
    "error": "\033[1;31m",
    "info": "\033[1;37m",
    "reset": "\033[0m"
}

class UltraFastLegalAnalyzer:
    def __init__(self):
        self.query_count = 0
        self.session_start = datetime.now()
        self.total_time = 0
        self.successful_queries = 0
        self.executor = ThreadPoolExecutor(max_workers=4)  # Increased workers

    def validate_legal_query(self, query: str) -> bool:
        query = query.lower().strip('?.,!')

        # Broad legal indicators interpreted under Pakistani law
        LEGAL_INDICATORS = [
            'murder', 'theft', 'fraud', 'rape', 'trial', 'appeal', 'law', 'crime',
            'contract', 'tort', 'negligence', 'liability', 'compensation',
            'family', 'divorce', 'marriage', 'nikah', 'custody', 'inheritance',
            'court', 'judge', 'case', 'lawyer', 'ppc','penal code', 'crpc', 'qanun',
            'section', 'article', 'act', 'petition', 'constitutional', 'sharia'
            'constitution of pakistan', 'constitution 1973', '1973 constitution',
            'code of criminal procedure', 'crpc', 'criminal procedure code',
            'code of civil procedure', 'cpc', 'civil procedure code',
            'rules of business', 'rule of business', 'estacode',
            
            # Legal codes and statutes
            'pakistan penal code', 'ppc', 'qanoon-e-shahadat', 'evidence act',
            'limitation act', 'contract act', 'transfer of property act',
            'specific relief act', 'guardians and wards act',
            'west pakistan family courts act', 'muslim family laws ordinance',
            
            # Legal procedures
            'fir', 'first information report', 'bail', 'anticipatory bail',
            'appeal', 'revision', 'writ petition', 'constitutional petition',
            'suo motu', 'judicial review', 'stay order', 'injunction',
            
            # Court system
            'supreme court', 'high court', 'session court', 'magistrate',
            'civil judge', 'family court', 'banking court', 'anti-terrorism court',
            'district judiciary', 'lower judiciary', 'special court',
            
            # Legal roles
            'advocate', 'barrister', 'pleader', 'public prosecutor',
            'district attorney', 'amicus curiae', 'judicial officer',
            
            # Government service matters
            'government servant', 'civil servant', 'bps', 'basic pay scale',
            'promotion', 'seniority', 'appointment', 'termination',
            'suspension', 'disciplinary', 'departmental inquiry',
            'efficiency and discipline', 'conduct rules', 'leave rules',
            'pension rules', 'retirement', 'lien', 'regularization',
            'probation', 'confirmation', 'service matter',
            
            # Islamic legal terms
            'sharia', 'islamic law', 'hudood', 'qisas', 'diyat', 'zina',
            'talaq', 'khula', 'nikah', 'iddat', 'mehr', 'inheritance',
            'wasiat', 'waqf', 'fatwa',
            
            # Common legal concepts
            'jurisdiction', 'precedent', 'stare decisis', 'obiter dicta',
            'ratio decidendi', 'plaint', 'written statement', 'affidavit',
            'discovery', 'interrogatories', 'execution', 'decree',
            'judgment', 'order', 'verdict'
            
             # 1. CONSTITUTIONAL LAW
        'constitution of pakistan', '1973 constitution', 'constitutional petition',
        'article 184', 'article 199', 'article 62', 'article 63', 'fundamental rights',
        'eighteenth amendment', 'national assembly', 'senate', 'provincial assembly',
        'supreme judicial council', 'chief justice', 'judicial activism',
        
        # 2. CRIMINAL LAW
        'pakistan penal code', 'ppc', 'section 302', 'section 376', 'section 420',
        'criminal procedure code', 'crpc', 'fir', 'bailable offense', 'non-bailable',
        'anticipatory bail', 'remand', 'qatl', 'dacoity', 'hurt', 'defamation',
        'cyber crime', 'prevention of electronic crimes act', 'peca',
        
        # 3. CIVIL LAW
        'civil procedure code', 'cpc', 'specific relief act', 'limitation act',
        'contract act', 'transfer of property act', 'easements act',
        'partnership act', 'arbitration act', 'negotiable instruments act',
        
        # 4. SERVICE & ADMINISTRATIVE LAW
        'estacode', 'rules of business', 'government servant rules',
        'civil servants act', 'punjab civil servants act', 'sindh civil servants act',
        'departmental inquiry', 'efficiency & discipline', 'penalty',
        'appeal to federal service tribunal', 'service tribunal act',
        'delegation of financial powers', 'peeda', 'punjab employees efficiency',
        
        # 5. FAMILY LAW
        'muslim family laws ordinance', 'dissolution of muslim marriages act',
        'guardians and wards act', 'child marriage restraint act', 'dower',
        'maintenance', 'custody of children', 'succession act', 'inheritance',
        'family court', 'khula', 'talaq', 'nikahnama', 'polygamy',
        
        # 6. PROPERTY & LAND LAW
        'land revenue act', 'west pakistan land reforms act', 'urban rent',
        'tenant', 'eviction', 'preemption', 'muslim personal law',
        'transfer of property', 'registry', 'mutation', 'qabza',
        
        # 7. TAXATION LAWS
        'income tax ordinance', 'sales tax act', 'federal excise act',
        'customs act', 'tax reference', 'appeal to atir', 'appeal to high court',
        
        # 8. CORPORATE/COMMERCIAL LAWS
        'companies act', 'securities act', 'contract', 'breach of contract',
        'specific performance', 'banking court', 'financial institution',
        'corporate law', 'mergers and acquisitions',
        
        # 9. SPECIAL LAWS
        'anti-terrorism act', 'narcotics act', 'arms ordinance',
        'trafficking in persons', 'domestic violence', 'harassment at workplace',
        'environmental law', 'consumer protection', 'competition act',
        
        # 10. JUDICIARY & LEGAL PROFESSION
        'legal practitioner', 'bar council', 'high court rules',
        'supreme court rules', 'contempt of court', 'perjury',
        'judicial misconduct', 'case law', 'precedent', 'jurisprudence',
        
        # 11. INTERNATIONAL LAW
        'vienna convention', 'international law', 'treaty',
        'extradition', 'dual nationality', 'refugee law',
        
        # COMMON LEGAL TERMS
        'jurisdiction', 'cause of action', 'res judicata', 'stare decisis',
        'mens rea', 'actus reus', 'burden of proof', 'beyond reasonable doubt',
        'preponderance of probability', 'affidavit', 'injunction',
        'stay order', 'interim relief', 'execution petition'
        ]

        return any(term in query for term in LEGAL_INDICATORS)

    def format_response(self, response: Dict[str, Any]) -> str:
        time_indicator = self.show_response_time(response)

        output = [
            f"{FORMAT['header']}⚖️ ANALYSIS #{self.query_count} {time_indicator}",
            f"{FORMAT['info']}{response['answer']}{FORMAT['reset']}"
        ]

        if response.get("sources"):
            output.append(f"\n{FORMAT['header']}📚 SOURCES:{FORMAT['reset']}")
            output.extend(f"  • {src.get('citation', 'Source')}" for src in response["sources"][:2])

        return "\n".join(output)

    async def analyze_query_async(self, query: str) -> Dict[str, Any]:
        self.query_count += 1
        start_time = time.perf_counter()

        if not self.validate_legal_query(query):
            return {
                "status": "ERROR",
                "error": "⚠️ This system only answers legal queries.",
                "processing_time": time.perf_counter() - start_time
            }

        if cached := ultra_fast_qa_chain.get_cached(query):
            return {
                "status": "SUCCESS",
                "answer": cached["answer"],
                "sources": cached.get("sources", []),
                "processing_time": 0.1
            }

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor,
                ultra_fast_qa_chain.query,
                query
            )

            if "error" in result:
                return {
                    "status": "ERROR",
                    "error": result["error"],
                    "processing_time": time.perf_counter() - start_time
                }

            # Handle both streaming and direct responses
            if "stream" in result:
                return {
                    "status": "STREAMING",
                    "stream": result["stream"],
                    "processing_time": time.perf_counter() - start_time
                }
            elif "answer" in result:
                return {
                    "status": "SUCCESS",
                    "answer": result["answer"],
                    "sources": result.get("sources", []),
                    "processing_time": time.perf_counter() - start_time
                }
            else:
                return {
                    "status": "ERROR",
                    "error": "Unexpected response format from QA chain",
                    "processing_time": time.perf_counter() - start_time
                }

        except Exception as e:
            return {
                "status": "ERROR",
                "error": f"System error: {str(e)}",
                "processing_time": time.perf_counter() - start_time
            }

    def analyze_query(self, query: str) -> Dict[str, Any]:
        return asyncio.run(self.analyze_query_async(query))
    
    def show_response_time(self, response: Dict[str, Any]) -> str:
        """Display response time with appropriate formatting"""
        processing_time = response.get("processing_time", 0)
        
        # Debug: show what's in the response
        if processing_time == 0:
            print(f"{FORMAT['header']}DEBUG: Response keys: {list(response.keys())}{FORMAT['reset']}")
            print(f"{FORMAT['header']}DEBUG: Processing time: {processing_time}{FORMAT['reset']}")
        
        if processing_time < 1:
            return f"{FORMAT['success']}⚡ {processing_time:.2f}s{FORMAT['reset']}"
        elif processing_time < 3:
            return f"{FORMAT['info']}⏱️ {processing_time:.2f}s{FORMAT['reset']}"
        elif processing_time < 8:
            return f"{FORMAT['header']}⏳ {processing_time:.2f}s{FORMAT['reset']}"
        else:
            return f"{FORMAT['error']}🐢 {processing_time:.2f}s{FORMAT['reset']}"


def main():
    analyzer = UltraFastLegalAnalyzer()
    parser = argparse.ArgumentParser(
        description="⚡ Ultra-Fast Legal Analysis System",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--query", "-q", type=str, help="Direct legal query")
    parser.add_argument("--test", "-t", action="store_true", help="Run system test")
    parser.add_argument("--benchmark", "-b", action="store_true", help="Run performance benchmark")
    
    args = parser.parse_args()
    
    if args.test:
        run_system_test(analyzer)
    elif args.benchmark:
        run_benchmark(analyzer)
    elif args.query:
        response = analyzer.analyze_query(args.query)
        if response["status"] == "SUCCESS":
            print(analyzer.format_response(response))
        else:
            print(f"{FORMAT['error']}❌ {response['error']}{FORMAT['reset']}")
            sys.exit(1)
    else:
        interactive_session(analyzer)

def run_system_test(analyzer):
    """Ultra-fast system test"""
    test_query = "What is a contract?"
    response = analyzer.analyze_query(test_query)
    
    if response["status"] == "SUCCESS":
        print(f"{FORMAT['success']}✅ TEST PASSED ({response['processing_time']:.1f}s){FORMAT['reset']}")
        if response['processing_time'] < 10:
            print(f"{FORMAT['success']}🚀 EXCELLENT PERFORMANCE{FORMAT['reset']}")
    else:
        print(f"{FORMAT['error']}❌ TEST FAILED: {response['error']}{FORMAT['reset']}")

def run_benchmark(analyzer):
    """Optimized benchmark with parallel processing"""
    test_queries = [
        "What is negligence?",
        "Define breach of contract", 
        "Elements of fraud",
        "What is consideration?",
        "Define tort liability"
    ]
    
    print(f"{FORMAT['header']}🏃 PERFORMANCE BENCHMARK{FORMAT['reset']}")
    
    start_time = time.perf_counter()
    successful = 0
    total_query_time = 0
    
    for i, query in enumerate(test_queries, 1):
        print(f"Query {i}/{len(test_queries)}: {query[:30]}...", end=" ")
        response = analyzer.analyze_query(query)
        
        if response["status"] == "SUCCESS":
            total_query_time += response['processing_time']
            successful += 1
            print(f"{FORMAT['success']}✅ ({response['processing_time']:.1f}s){FORMAT['reset']}")
        else:
            print(f"{FORMAT['error']}❌{FORMAT['reset']}")
    
    total_time = time.perf_counter() - start_time
    
    if successful:
        avg_time = total_query_time / successful
        queries_per_min = 60 / avg_time if avg_time > 0 else 0
        
        print(f"\n📊 RESULTS:")
        print(f"   Average: {avg_time:.1f}s per query")
        print(f"   Throughput: {queries_per_min:.1f} queries/minute")
        print(f"   Success Rate: {successful}/{len(test_queries)}")
        
        if avg_time < 8:
            print(f"{FORMAT['success']}🚀 EXCELLENT - Under 8 seconds{FORMAT['reset']}")
        elif avg_time < 15:
            print(f"{FORMAT['info']}⚡ GOOD - Under 15 seconds{FORMAT['reset']}")
        else:
            print(f"{FORMAT['error']}🐌 NEEDS OPTIMIZATION - Over 15 seconds{FORMAT['reset']}")

def interactive_session(analyzer):
    print(f"\n{FORMAT['header']}⚖️ ULTRA-FAST LEGAL CONSOLE{FORMAT['reset']}")
    print("💡 Commands: test, stats, benchmark, exit")
    print("🚀 Optimized for sub-10 second responses\n")
    
    while True:
        try:
            query = input(f"{FORMAT['header']}Query:{FORMAT['reset']} ").strip()
            
            if query.lower() in ('exit', 'quit', 'q'):
                print_session_stats(analyzer)
                break
            elif query.lower() == 'test':
                run_system_test(analyzer)
                continue
            elif query.lower() == 'benchmark':
                run_benchmark(analyzer)
                continue
            elif query.lower() == 'stats':
                print_session_stats(analyzer)
                continue
            elif not query:
                continue
            
            print("🔍 Processing...", end="", flush=True)
            response = analyzer.analyze_query(query)
            print("\r" + " " * 15 + "\r", end="")
            
            if response["status"] == "SUCCESS":
                print(f"{analyzer.format_response(response)}\n")
            elif response["status"] == "STREAMING":
                time_indicator = analyzer.show_response_time(response)
                print(f"{FORMAT['header']}⚖️ ANALYSIS #{analyzer.query_count} {time_indicator}{FORMAT['reset']}")
                print(f"{FORMAT['info']}", end="", flush=True)
                
                start_stream_time = time.time()
                # Stream the response word by word
                for chunk in response["stream"]:
                    if 'result' in chunk:
                        for word in chunk['result'].split():
                            print(word, end=" ", flush=True)
                            time.sleep(0.05)  # Adjust delay as needed
                
                stream_duration = time.time() - start_stream_time
                print(f"{FORMAT['reset']}")
                print(f"{FORMAT['info']}⏱️ Stream duration: {stream_duration:.2f}s{FORMAT['reset']}\n")
            else:
                print(f"{FORMAT['error']}❌ {response['error']}{FORMAT['reset']}\n")
                
        except KeyboardInterrupt:
            print(f"\n{FORMAT['header']}Session ended{FORMAT['reset']}")
            break
        except Exception as e:
            print(f"\n{FORMAT['error']}System error: {str(e)}{FORMAT['reset']}\n")

def print_session_stats(analyzer):
    """Optimized stats display"""
    if analyzer.query_count:
        avg_time = analyzer.total_time / analyzer.query_count
        success_rate = (analyzer.successful_queries / analyzer.query_count) * 100
        
        print(f"\n📈 SESSION STATISTICS:")
        print(f"   Queries: {analyzer.query_count}")
        print(f"   Success Rate: {success_rate:.1f}%")
        print(f"   Average Time: {avg_time:.1f}s")
        print(f"   Total Time: {analyzer.total_time:.1f}s")
        
        if avg_time < 10:
            print(f"{FORMAT['success']}🚀 Excellent performance!{FORMAT['reset']}")

if __name__ == "__main__":
    main()